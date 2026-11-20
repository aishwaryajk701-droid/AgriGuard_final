@router.get(chr(34)+/health+chr(34))
def gee_health():
    connected = gee_initialize(force=True)
    return {
        chr(34)+connected+chr(34)+: connected,
        chr(34)+status+chr(34)+: chr(34)+connected+chr(34)+ if connected else chr(34)+not_connected+chr(34),
    }
