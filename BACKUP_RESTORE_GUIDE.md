# Private backup and restore — TEST ONLY

After each successful mutating POST, the local server writes a consistent SQLite backup in runtime/{mode}/backups/BabaSultan_PRIVATE_YYYY-MM-DD.zip. Read-only history, login and logout do not refresh it. It replaces that day's backup atomically; earlier days are retained. The Owner may also download a PRIVATE backup from Home. Do not share these files: they contain customer/payment details and salted PIN hashes. They are not encrypted; restrict filesystem access and copy to a separately controlled location. An on-screen backup warning means the POS commit still succeeded but the daily backup failed.

Restore only while the server is stopped and to a **new empty runtime directory**. Example on Windows, from the extracted package root:

    py -3 START_LOCAL.py --mode test --data-dir "C:\BabaSultan\RestoreTrial" --restore-backup "C:\Secure\BabaSultan_PRIVATE_2026-11-27.zip"

The server checks mode, schema, zip members, SHA256 and SQLite integrity before atomic placement. It refuses an existing database. Reopen Home, sign in with the original Owner credentials, compare order/payment counts and run an audit check. The test suite exercises a complete POS backup, restore, corrupted fingerprint and restart.

TimeClock V4 keeps its own PRIVATE JSON backup from its manager view. That backup is not contained in the SQLite zip and is not part of the server's automatic daily backup. Verify it in a separate empty browser profile following TC_V4_STATUS_AR.md before relying on it. No test of OneDrive Version history or recovery has been completed.
