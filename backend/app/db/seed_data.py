"""French PCG (Plan Comptable Général) reference data seed.

This module contains the French chart of accounts reference data
used for account classification and validation.
"""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import duckdb

logger = logging.getLogger(__name__)

# =============================================================================
# French PCG Reference Data
# =============================================================================
# Structure: (account_number, account_label, account_class, account_type)

PCG_ACCOUNTS: list[tuple[str, str, int, str]] = [
    # Class 1: Comptes de capitaux (Capital accounts) - equity
    ("10", "Capital et réserves", 1, "equity"),
    ("101", "Capital", 1, "equity"),
    ("106", "Réserves", 1, "equity"),
    ("108", "Compte de l'exploitant", 1, "equity"),
    ("11", "Report à nouveau", 1, "equity"),
    ("12", "Résultat de l'exercice", 1, "equity"),
    ("13", "Subventions d'investissement", 1, "equity"),
    ("14", "Provisions réglementées", 1, "equity"),
    ("15", "Provisions pour risques et charges", 1, "liability"),
    ("16", "Emprunts et dettes assimilées", 1, "liability"),
    ("17", "Dettes rattachées à des participations", 1, "liability"),
    ("18", "Comptes de liaison des établissements", 1, "equity"),
    # Class 2: Comptes d'immobilisations (Fixed assets) - asset
    ("20", "Immobilisations incorporelles", 2, "asset"),
    ("201", "Frais d'établissement", 2, "asset"),
    ("203", "Frais de recherche et développement", 2, "asset"),
    ("205", "Concessions et droits similaires", 2, "asset"),
    ("206", "Droit au bail", 2, "asset"),
    ("207", "Fonds commercial", 2, "asset"),
    ("208", "Autres immobilisations incorporelles", 2, "asset"),
    ("21", "Immobilisations corporelles", 2, "asset"),
    ("211", "Terrains", 2, "asset"),
    ("213", "Constructions", 2, "asset"),
    ("215", "Installations techniques", 2, "asset"),
    ("218", "Autres immobilisations corporelles", 2, "asset"),
    ("23", "Immobilisations en cours", 2, "asset"),
    ("26", "Participations et créances rattachées", 2, "asset"),
    ("27", "Autres immobilisations financières", 2, "asset"),
    ("28", "Amortissements des immobilisations", 2, "asset"),
    ("29", "Dépréciations des immobilisations", 2, "asset"),
    # Class 3: Comptes de stocks (Inventory) - asset
    ("31", "Matières premières", 3, "asset"),
    ("32", "Autres approvisionnements", 3, "asset"),
    ("33", "En-cours de production de biens", 3, "asset"),
    ("34", "En-cours de production de services", 3, "asset"),
    ("35", "Stocks de produits", 3, "asset"),
    ("37", "Stocks de marchandises", 3, "asset"),
    ("39", "Dépréciations des stocks", 3, "asset"),
    # Class 4: Comptes de tiers (Third-party accounts) - asset/liability
    ("40", "Fournisseurs et comptes rattachés", 4, "liability"),
    ("401", "Fournisseurs", 4, "liability"),
    ("403", "Fournisseurs - Effets à payer", 4, "liability"),
    ("404", "Fournisseurs d'immobilisations", 4, "liability"),
    ("408", "Fournisseurs - Factures non parvenues", 4, "liability"),
    ("409", "Fournisseurs débiteurs", 4, "asset"),
    ("41", "Clients et comptes rattachés", 4, "asset"),
    ("411", "Clients", 4, "asset"),
    ("413", "Clients - Effets à recevoir", 4, "asset"),
    ("416", "Clients douteux ou litigieux", 4, "asset"),
    ("418", "Clients - Produits non encore facturés", 4, "asset"),
    ("419", "Clients créditeurs", 4, "liability"),
    ("42", "Personnel et comptes rattachés", 4, "liability"),
    ("421", "Personnel - Rémunérations dues", 4, "liability"),
    ("43", "Sécurité sociale et autres organismes sociaux", 4, "liability"),
    ("44", "État et autres collectivités publiques", 4, "liability"),
    ("445", "État - Taxes sur le chiffre d'affaires", 4, "liability"),
    ("447", "Autres impôts, taxes et versements assimilés", 4, "liability"),
    ("45", "Groupe et associés", 4, "asset"),
    ("46", "Débiteurs divers et créditeurs divers", 4, "asset"),
    ("47", "Comptes transitoires ou d'attente", 4, "asset"),
    ("48", "Comptes de régularisation", 4, "asset"),
    ("49", "Dépréciations des comptes de tiers", 4, "asset"),
    # Class 5: Comptes financiers (Financial accounts) - asset
    ("50", "Valeurs mobilières de placement", 5, "asset"),
    ("51", "Banques, établissements financiers", 5, "asset"),
    ("512", "Banques", 5, "asset"),
    ("514", "Chèques postaux", 5, "asset"),
    ("53", "Caisse", 5, "asset"),
    ("54", "Régies d'avances et accréditifs", 5, "asset"),
    ("58", "Virements internes", 5, "asset"),
    ("59", "Dépréciations des comptes financiers", 5, "asset"),
    # Class 6: Comptes de charges (Expenses) - expense
    # CRITICAL: These accounts are used for ACHATS, PERSONNEL, and other expense aggregates
    ("60", "Achats", 6, "expense"),
    ("601", "Achats stockés - Matières premières", 6, "expense"),
    ("602", "Achats stockés - Autres approvisionnements", 6, "expense"),
    ("604", "Achats d'études et prestations de services", 6, "expense"),
    ("605", "Achats de matériel, équipements et travaux", 6, "expense"),
    ("606", "Achats non stockés de matières et fournitures", 6, "expense"),
    ("607", "Achats de marchandises", 6, "expense"),
    ("608", "Frais accessoires d'achat", 6, "expense"),
    ("609", "Rabais, remises et ristournes obtenus", 6, "expense"),
    ("61", "Services extérieurs", 6, "expense"),
    ("611", "Sous-traitance générale", 6, "expense"),
    ("612", "Redevances de crédit-bail", 6, "expense"),
    ("613", "Locations", 6, "expense"),
    ("614", "Charges locatives et de copropriété", 6, "expense"),
    ("615", "Entretien et réparations", 6, "expense"),
    ("616", "Primes d'assurances", 6, "expense"),
    ("617", "Études et recherches", 6, "expense"),
    ("618", "Divers", 6, "expense"),
    ("619", "Rabais, remises et ristournes obtenus", 6, "expense"),
    ("62", "Autres services extérieurs", 6, "expense"),
    ("621", "Personnel extérieur à l'entreprise", 6, "expense"),
    ("622", "Rémunérations d'intermédiaires et honoraires", 6, "expense"),
    ("623", "Publicité, publications, relations publiques", 6, "expense"),
    ("624", "Transports de biens et transports collectifs", 6, "expense"),
    ("625", "Déplacements, missions et réceptions", 6, "expense"),
    ("626", "Frais postaux et de télécommunications", 6, "expense"),
    ("627", "Services bancaires et assimilés", 6, "expense"),
    ("628", "Divers", 6, "expense"),
    ("629", "Rabais, remises et ristournes obtenus", 6, "expense"),
    ("63", "Impôts, taxes et versements assimilés", 6, "expense"),
    ("631", "Impôts, taxes et versements assimilés sur rémunérations", 6, "expense"),
    ("633", "Impôts, taxes et versements assimilés sur rémunérations", 6, "expense"),
    ("635", "Autres impôts, taxes et versements assimilés", 6, "expense"),
    ("64", "Charges de personnel", 6, "expense"),
    ("641", "Rémunérations du personnel", 6, "expense"),
    ("644", "Rémunération du travail de l'exploitant", 6, "expense"),
    ("645", "Charges de sécurité sociale et de prévoyance", 6, "expense"),
    ("646", "Cotisations sociales personnelles de l'exploitant", 6, "expense"),
    ("647", "Autres charges sociales", 6, "expense"),
    ("648", "Autres charges de personnel", 6, "expense"),
    ("65", "Autres charges de gestion courante", 6, "expense"),
    ("651", "Redevances pour concessions, brevets, licences", 6, "expense"),
    ("654", "Pertes sur créances irrécouvrables", 6, "expense"),
    ("658", "Charges diverses de gestion courante", 6, "expense"),
    ("66", "Charges financières", 6, "expense"),
    ("661", "Charges d'intérêts", 6, "expense"),
    ("664", "Pertes sur créances liées à des participations", 6, "expense"),
    ("665", "Escomptes accordés", 6, "expense"),
    ("666", "Pertes de change", 6, "expense"),
    ("667", "Charges nettes sur cessions de VMP", 6, "expense"),
    ("668", "Autres charges financières", 6, "expense"),
    ("67", "Charges exceptionnelles", 6, "expense"),
    ("671", "Charges exceptionnelles sur opérations de gestion", 6, "expense"),
    ("675", "Valeurs comptables des éléments d'actif cédés", 6, "expense"),
    ("678", "Autres charges exceptionnelles", 6, "expense"),
    ("68", "Dotations aux amortissements et provisions", 6, "expense"),
    ("681", "Dotations aux amortissements et provisions - Charges d'exploitation", 6, "expense"),
    ("686", "Dotations aux amortissements et provisions - Charges financières", 6, "expense"),
    ("687", "Dotations aux amortissements et provisions - Charges exceptionnelles", 6, "expense"),
    ("69", "Participation des salariés - Impôts sur les bénéfices", 6, "expense"),
    ("691", "Participation des salariés aux résultats", 6, "expense"),
    ("695", "Impôts sur les bénéfices", 6, "expense"),
    # Class 7: Comptes de produits (Revenue) - revenue
    # CRITICAL: These accounts are used for CA (Chiffre d'Affaires) aggregate
    ("70", "Ventes de produits fabriqués, prestations de services", 7, "revenue"),
    ("701", "Ventes de produits finis", 7, "revenue"),
    ("702", "Ventes de produits intermédiaires", 7, "revenue"),
    ("703", "Ventes de produits résiduels", 7, "revenue"),
    ("704", "Travaux", 7, "revenue"),
    ("705", "Études", 7, "revenue"),
    ("706", "Prestations de services", 7, "revenue"),
    ("707", "Ventes de marchandises", 7, "revenue"),
    ("708", "Produits des activités annexes", 7, "revenue"),
    ("709", "Rabais, remises et ristournes accordés", 7, "revenue"),
    ("71", "Production stockée", 7, "revenue"),
    ("713", "Variation des stocks d'en-cours et de produits", 7, "revenue"),
    ("72", "Production immobilisée", 7, "revenue"),
    ("721", "Immobilisations incorporelles", 7, "revenue"),
    ("722", "Immobilisations corporelles", 7, "revenue"),
    ("74", "Subventions d'exploitation", 7, "revenue"),
    ("75", "Autres produits de gestion courante", 7, "revenue"),
    ("751", "Redevances pour concessions, brevets, licences", 7, "revenue"),
    ("752", "Revenus des immeubles non affectés", 7, "revenue"),
    ("758", "Produits divers de gestion courante", 7, "revenue"),
    ("76", "Produits financiers", 7, "revenue"),
    ("761", "Produits de participations", 7, "revenue"),
    ("762", "Produits des autres immobilisations financières", 7, "revenue"),
    ("763", "Revenus des autres créances", 7, "revenue"),
    ("764", "Revenus des valeurs mobilières de placement", 7, "revenue"),
    ("765", "Escomptes obtenus", 7, "revenue"),
    ("766", "Gains de change", 7, "revenue"),
    ("767", "Produits nets sur cessions de VMP", 7, "revenue"),
    ("768", "Autres produits financiers", 7, "revenue"),
    ("77", "Produits exceptionnels", 7, "revenue"),
    ("771", "Produits exceptionnels sur opérations de gestion", 7, "revenue"),
    ("775", "Produits des cessions d'éléments d'actif", 7, "revenue"),
    ("778", "Autres produits exceptionnels", 7, "revenue"),
    ("78", "Reprises sur amortissements et provisions", 7, "revenue"),
    ("781", "Reprises sur amortissements et provisions - Produits d'exploitation", 7, "revenue"),
    ("786", "Reprises sur provisions - Produits financiers", 7, "revenue"),
    ("787", "Reprises sur provisions - Produits exceptionnels", 7, "revenue"),
    ("79", "Transferts de charges", 7, "revenue"),
    ("791", "Transferts de charges d'exploitation", 7, "revenue"),
    ("796", "Transferts de charges financières", 7, "revenue"),
    ("797", "Transferts de charges exceptionnelles", 7, "revenue"),
]


def seed_accounts(conn: "duckdb.DuckDBPyConnection") -> int:
    """Seed the accounts table with French PCG reference data.

    This function is idempotent - it uses INSERT OR REPLACE to handle
    existing records without duplication.

    Args:
        conn: An active DuckDB connection.

    Returns:
        Number of accounts inserted/updated.
    """
    logger.info(f"Seeding {len(PCG_ACCOUNTS)} French PCG accounts...")

    # Use INSERT OR REPLACE for idempotent seeding
    insert_sql = """
    INSERT OR REPLACE INTO accounts (account_number, account_label, account_class, account_type)
    VALUES (?, ?, ?, ?)
    """

    for account in PCG_ACCOUNTS:
        conn.execute(insert_sql, account)

    logger.info(f"Successfully seeded {len(PCG_ACCOUNTS)} accounts")
    return len(PCG_ACCOUNTS)


def get_accounts_by_class(conn: "duckdb.DuckDBPyConnection", account_class: int) -> list[tuple[str, str, str]]:
    """Get all accounts for a specific class.

    Args:
        conn: An active DuckDB connection.
        account_class: The account class (1-7).

    Returns:
        List of tuples (account_number, account_label, account_type).
    """
    result = conn.execute(
        "SELECT account_number, account_label, account_type FROM accounts WHERE account_class = ? ORDER BY account_number",
        [account_class],
    ).fetchall()
    return result

