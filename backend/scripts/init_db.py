"""
Database initialization script.

This script creates all database tables and optionally seeds initial data.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.db.base import create_tables
from app.db.session import SessionLocal
from app.db.models import Market
from datetime import datetime, timedelta


def init_database(seed_data: bool = True):
    """
    Initialize the database.

    Args:
        seed_data: Whether to seed initial data
    """
    print("Creating database tables...")
    create_tables()
    print("✓ Tables created successfully!")

    if seed_data:
        print("\nSeeding initial data...")
        seed_initial_data()
        print("✓ Initial data seeded successfully!")

    print("\n🎯 Database initialized! You can now start the server.")


def seed_initial_data():
    """Seed the database with initial markets"""
    db = SessionLocal()

    try:
        # Check if markets already exist
        existing_markets = db.query(Market).count()
        if existing_markets > 0:
            print(f"  ℹ Database already has {existing_markets} markets. Skipping seed.")
            return

        # Create sample markets
        markets = [
            Market(
                title="Will AI surpass human performance in coding by 2027?",
                description="This market resolves YES if an AI system can consistently outperform human software engineers on standard coding benchmarks by the end of 2027.",
                status='open',
                closes_at=datetime.utcnow() + timedelta(days=365)
            ),
            Market(
                title="Will Bitcoin reach $100,000 before 2026 ends?",
                description="This market resolves YES if Bitcoin's price reaches or exceeds $100,000 USD on any major exchange before December 31, 2026.",
                status='open',
                closes_at=datetime.utcnow() + timedelta(days=300)
            ),
            Market(
                title="Will there be a major AI regulation bill passed in the US in 2026?",
                description="This market resolves YES if a significant AI regulation bill is signed into law in the United States during 2026.",
                status='open',
                closes_at=datetime.utcnow() + timedelta(days=350)
            ),
            Market(
                title="Sample Resolved Market - Testing",
                description="This is a sample market for testing purposes. Already resolved to YES.",
                status='resolved',
                resolution='yes',
                resolution_reason="Sample market for testing",
                resolved_at=datetime.utcnow() - timedelta(days=1)
            )
        ]

        for market in markets:
            db.add(market)

        db.commit()
        print(f"  ✓ Created {len(markets)} sample markets")

    except Exception as e:
        print(f"  ✗ Error seeding data: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Initialize XO Arena database")
    parser.add_argument(
        "--no-seed",
        action="store_true",
        help="Skip seeding initial data"
    )

    args = parser.parse_args()

    init_database(seed_data=not args.no_seed)
