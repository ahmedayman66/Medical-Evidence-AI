"""
Database Reset Script for Production Deployment.
Wipes all demo audit logs, conversations, test messages, and demo clinician accounts.
Retains a clean schema and optional root Administrator account.
"""

import sys
import logging
from backend.database import reset_database_for_production

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main() -> None:
    logger.info("Starting database reset for production...")
    deleted_stats = reset_database_for_production(keep_admin=True)
    
    print("\n==========================================")
    print("  PRODUCTION DATABASE RESET COMPLETE")
    print("==========================================")
    for table, count in deleted_stats.items():
        print(f" - Table '{table}': {count} rows wiped")
    print("------------------------------------------")
    print(" Default Admin Account Preserved:")
    print("   Email: admin@medical-ai.com")
    print("   Role: admin")
    print("==========================================\n")

if __name__ == "__main__":
    main()
