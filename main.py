#!/bin/env python
"""The main entry point for the bot."""

from contextlib import contextmanager
import json
import csv

import typer
from sqlalchemy_utils.functions import database_exists, create_database, drop_database

from hetznerbot.config import config
from hetznerbot.db import engine, base, get_session
from hetznerbot.models import *  # noqa
from hetznerbot.hetznerbot import init_app
from hetznerbot.helper.hetzner import get_hetzner_offers, update_offers

cli = typer.Typer()


@contextmanager
def wrap_echo(msg: str):
    typer.echo(f"{msg}... ", nl=False)
    yield
    typer.echo("done.")


@contextmanager
def command_session():
    """Provide a database session that is closed once the command is done."""
    session = get_session()
    try:
        yield session
    finally:
        session.remove()


@cli.command()
def dump_offers():
    """Download the current live Hetzner offer data to ./offers.json."""
    offers = get_hetzner_offers()
    if offers is None:
        raise typer.Exit(code=1)

    with open("offers.json", "w") as f:
        json.dump(offers, f, indent=2)
    print(f"Wrote {len(offers)} offers to offers.json")


@cli.command()
def pull_offers():
    """Download live Hetzner offers and update the database."""
    incoming_offers = get_hetzner_offers()
    if incoming_offers is None:
        raise typer.Exit(code=1)

    with command_session() as session:
        offers = update_offers(session, incoming_offers)
        typer.echo(f"Updated {len(offers)} offers in the database.")


@cli.command()
def initdb(exist_ok: bool = False, drop_existing: bool = False):
    """Set up the database.

    Can be used to remove an existing database.
    """
    db_url = engine.url
    typer.echo(f"Using database at {db_url}")

    exists = database_exists(db_url)
    if exists:
        if drop_existing:
            with wrap_echo("Dropping database"):
                drop_database(db_url)
            exists = False
        elif not exist_ok:
            typer.echo(
                "Database already exists, aborting.\n"
                "Use --exist-ok if you are sure the database is uninitialized and contains no data.\n"
                "Use --drop-existing if you want to recreate it.",
                err=True,
            )
            return

    if not exists:
        with wrap_echo("Creating database"):
            create_database(db_url)

    with wrap_echo("Creating metadata"):
        base.metadata.create_all(bind=engine)
        pass

    typer.echo("Database initialization complete.")


@cli.command()
def run():
    """Actually start the bot."""
    app = init_app()

    if config["webhook"]["enabled"]:
        typer.echo("Starting the bot in webhook mode.")
        domain = config["webhook"]["domain"]
        token = config["webhook"]["token"]
        print("Starting up")
        app.run_webhook(
            listen="127.0.0.1",
            port=config["webhook"]["port"],
            url_path=config["webhook"]["token"],
            webhook_url=f"{domain}{token}",
            cert=config["webhook"]["cert_path"],
        )
    else:
        typer.echo("Starting the bot in polling mode.")
        app.run_polling()


@cli.command()
def import_cpu_data():
    """Import cpu data from the ./data/cpu_data.csv."""
    with command_session() as session, open("data/cpu_data.csv", newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        known_cpus = []
        for row in reader:
            # Check for duplicate entries in data
            if row["name"] in known_cpus:
                print(f"DUPLICATE CPU: {row['name']}")
                continue
            known_cpus.append(row["name"])

            cpu = session.get(Cpu, row["name"])

            if cpu is None:
                print(f"Adding new CPU {row['name']}")
                cpu = Cpu(row["name"].strip())
                session.add(cpu)
            else:
                print(f"Updating existing CPU {row['name']}")

            cpu.threads = row["threads"].strip()
            cpu.release_date = row["release_date"].strip()
            cpu.multi_thread_rating = row["multi_thread_rating"].strip()
            cpu.single_thread_rating = row["single_thread_rating"].strip()

        session.commit()


if __name__ == "__main__":
    try:
        cli()
    finally:
        # Close all pooled database connections before the interpreter exits.
        engine.dispose()
