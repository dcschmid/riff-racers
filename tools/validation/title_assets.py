"""Narrow provenance exception for the explicitly supplied official title logo."""
def supplied_logo(pack):
    return (pack.get('id') == 'riffcharged-racing-official-logo' and
        pack.get('origin') == 'user_supplied' and
        pack.get('license') == 'LicenseRef-User-Supplied-Riffcharged-Logo' and
        pack.get('source') == 'docs/reference/riffcharged-racing-logo.png' and
        pack.get('license_file') == 'assets/licenses/RIFFCHARGED-LOGO.txt' and
        pack.get('runtime_outputs') == ['assets/processed/ui/riffcharged-racing-logo.png'])
