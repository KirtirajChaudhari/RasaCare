#!/usr/bin/env python3
"""
Neo4j Knowledge Graph Initialization Script
============================================
Populates Neo4j with Ayurvedic knowledge base:
- Food nodes with dosha effects
- Herb nodes with properties
- Dosha nodes (Vata, Pitta, Kapha)
- Relationships: how foods/herbs affect doshas (4 relation types)

Usage:
  python backend/scripts/init_kg.py [--uri bolt://localhost:7687] [--user neo4j] [--password rasacare]
"""

import argparse
import logging
from typing import Optional

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class KGInitializer:
    """Initialize and populate Ayurvedic knowledge graph in Neo4j."""

    def __init__(self, uri: str, user: str, password: str):
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None

    def connect(self) -> bool:
        """Connect to Neo4j and verify connectivity."""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                connection_timeout=10,
            )
            self.driver.verify_connectivity()
            logger.info(f"✓ Connected to Neo4j at {self.uri}")
            return True
        except ServiceUnavailable as e:
            logger.error(f"✗ Failed to connect to Neo4j: {e}")
            return False

    def close(self) -> None:
        """Close the connection."""
        if self.driver:
            self.driver.close()

    def _run_query(self, query: str, **params) -> Optional[list]:
        """Execute a query and return results."""
        if not self.driver:
            return None
        with self.driver.session() as session:
            result = session.run(query, **params)
            return list(result)

    def _run_list_query(self, query: str, **params) -> list[str]:
        """Execute a query and return a list of name strings."""
        if not self.driver:
            return []
        with self.driver.session() as session:
            result = session.run(query, **params)
            return [record["name"] for record in result]

    def _run_record_query(self, query: str, **params) -> list[dict]:
        """Execute a query and return a list of dicts."""
        if not self.driver:
            return []
        with self.driver.session() as session:
            result = session.run(query, **params)
            return [dict(record) for record in result]

    def clear_db(self) -> None:
        """Clear all nodes and relationships. WARNING: Destructive!"""
        logger.warning("Clearing all nodes and relationships...")
        self._run_query("MATCH (n) DETACH DELETE n")
        logger.info("Database cleared")

    def create_schema(self) -> None:
        """Create constraints and indexes."""
        logger.info("Creating schema...")

        # Uniqueness constraints
        constraints = [
            "CREATE CONSTRAINT IF NOT EXISTS FOR (f:Food) REQUIRE f.name IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (h:Herb) REQUIRE h.name IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Dosha) REQUIRE d.name IS UNIQUE",
        ]

        for constraint in constraints:
            try:
                self._run_query(constraint)
                logger.info(f"  ✓ {constraint.split('FOR')[1].split('REQUIRE')[0].strip()}")
            except Exception as e:
                logger.warning(f"  ! Constraint may already exist: {e}")

    def create_doshas(self) -> None:
        """Create the three doshas."""
        logger.info("Creating doshas...")
        doshas = ["Vata", "Pitta", "Kapha"]
        for dosha in doshas:
            self._run_query(
                "MERGE (d:Dosha {name: $name})",
                name=dosha,
            )
            logger.info(f"  ✓ {dosha}")

    def load_foods(self) -> None:
        """Load Ayurvedic foods and their dosha effects."""
        logger.info("Loading foods and dosha relationships...")

        Foods_WITH_EFFECTS = [
            # Format: (food_name, [(dosha, relation_type, source), ...])
            # Relation types: aggravates, pacifies, increases, reduces
            ("Rice", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Wheat", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "neutral", "Classical Ayurveda"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Ghee", [
                ("Vata", "pacifies", "Sushruta Samhita"),
                ("Pitta", "pacifies", "Sushruta Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Honey", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Sesame Oil", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Coconut Oil", [
                ("Vata", "neutral", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Milk", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Yogurt", [
                ("Vata", "aggravates", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Chili", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "aggravates", "Charaka Samhita"),
                ("Kapha", "pacifies", "Classical Ayurveda"),
            ]),
            ("Turmeric", [
                ("Vata", "neutral", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Black Pepper", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Ginger", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Mung Beans", [
                ("Vata", "neutral", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Lentils", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "neutral", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Almonds", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "neutral", "Classical Ayurveda"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Banana", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Apple", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Garlic", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Onion", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Bitter Gourd", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Spinach", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Carrot", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Cucumber", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Dates", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "neutral", "Classical Ayurveda"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Pomegranate", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
        ]

        for food_name, effects in Foods_WITH_EFFECTS:
            # Create food node
            self._run_query(
                "MERGE (f:Food {name: $name})",
                name=food_name,
            )

            # Create relationships to doshas
            for dosha, relation_type, source in effects:
                if relation_type != "neutral":
                    self._run_query(
                        """
                        MATCH (f:Food {name: $food}), (d:Dosha {name: $dosha})
                        MERGE (f)-[r:RELATION {type: $type, source: $source}]->(d)
                        """,
                        food=food_name,
                        dosha=dosha,
                        type=relation_type,
                        source=source,
                    )

        logger.info(f"  ✓ Loaded {len(Foods_WITH_EFFECTS)} foods")

    def load_herbs(self) -> None:
        """Load Ayurvedic herbs and their dosha effects."""
        logger.info("Loading herbs and dosha relationships...")

        HERBS_WITH_EFFECTS = [
            ("Ashwagandha", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
            ("Brahmi", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Triphala", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Neem", [
                ("Vata", "aggravates", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Amla", [
                ("Vata", "neutral", "Classical Ayurveda"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Tulsi", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Cardamom", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Cumin", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Cinnamon", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "aggravates", "Classical Ayurveda"),
                ("Kapha", "pacifies", "Charaka Samhita"),
            ]),
            ("Licorice", [
                ("Vata", "pacifies", "Charaka Samhita"),
                ("Pitta", "pacifies", "Charaka Samhita"),
                ("Kapha", "aggravates", "Classical Ayurveda"),
            ]),
        ]

        for herb_name, effects in HERBS_WITH_EFFECTS:
            # Create herb node
            self._run_query(
                "MERGE (h:Herb {name: $name})",
                name=herb_name,
            )

            # Create relationships to doshas (using Entity for generic matching)
            for dosha, relation_type, source in effects:
                if relation_type != "neutral":
                    self._run_query(
                        """
                        MATCH (h:Herb {name: $herb}), (d:Dosha {name: $dosha})
                        MERGE (h)-[r:RELATION {type: $type, source: $source}]->(d)
                        """,
                        herb=herb_name,
                        dosha=dosha,
                        type=relation_type,
                        source=source,
                    )

        logger.info(f"  ✓ Loaded {len(HERBS_WITH_EFFECTS)} herbs")

    def verify_data(self) -> None:
        """Verify the data was loaded correctly."""
        logger.info("Verifying data...")

        # Neo4j 5.x compatible syntax
        food_count = len(self._run_list_query("MATCH (f:Food) RETURN f.name AS name"))
        herb_count = len(self._run_list_query("MATCH (h:Herb) RETURN h.name AS name"))
        dosha_count = len(self._run_list_query("MATCH (d:Dosha) RETURN d.name AS name"))

        # Count relationships
        rel_results = self._run_record_query("MATCH ()-[r:RELATION]->() RETURN COUNT(r) AS cnt")
        relation_count = rel_results[0]["cnt"] if rel_results else 0

        logger.info(f"  ✓ Foods: {food_count}")
        logger.info(f"  ✓ Herbs: {herb_count}")
        logger.info(f"  ✓ Doshas: {dosha_count}")
        logger.info(f"  ✓ Relationships: {relation_count}")

    def initialize(self, clear: bool = False) -> bool:
        """Run the full initialization."""
        logger.info("=" * 60)
        logger.info("Neo4j Knowledge Graph Initialization")
        logger.info("=" * 60)

        if not self.connect():
            return False

        try:
            if clear:
                self.clear_db()

            self.create_schema()
            self.create_doshas()
            self.load_foods()
            self.load_herbs()
            self.verify_data()

            logger.info("=" * 60)
            logger.info("✓ Neo4j Knowledge Graph initialized successfully!")
            logger.info("=" * 60)
            logger.info("\nWeb UI: http://localhost:7474")
            logger.info("Credentials: neo4j / rasacare")
            return True

        except Exception as e:
            logger.error(f"Initialization failed: {e}", exc_info=True)
            return False

        finally:
            self.close()


def main():
    parser = argparse.ArgumentParser(
        description="Initialize Neo4j with Ayurvedic knowledge base"
    )
    parser.add_argument(
        "--uri",
        default="bolt://localhost:7687",
        help="Neo4j connection URI (default: bolt://localhost:7687)",
    )
    parser.add_argument(
        "--user",
        default="neo4j",
        help="Neo4j username (default: neo4j)",
    )
    parser.add_argument(
        "--password",
        default="rasacare",
        help="Neo4j password (default: rasacare)",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear all existing data before loading (destructive)",
    )

    args = parser.parse_args()

    initializer = KGInitializer(args.uri, args.user, args.password)
    success = initializer.initialize(clear=args.clear)
    exit(0 if success else 1)


if __name__ == "__main__":
    main()
