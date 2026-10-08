"""Narrow provenance exception for the explicitly supplied official title logo."""
def supplied_logo(pack):
    return (pack.get('id') == 'riff-racers-official-logo' and
        pack.get('origin') == 'user_supplied' and
        pack.get('license') == 'LicenseRef-User-Supplied-Riff-Logo' and
        pack.get('source') == 'docs/reference/riff-racers-logo.png' and
        pack.get('license_file') == 'assets/licenses/RIFF-LOGO.txt' and
        pack.get('runtime_outputs') == ['assets/processed/ui/riff-racers-logo.png'])
