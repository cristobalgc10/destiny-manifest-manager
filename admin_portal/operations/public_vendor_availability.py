"""Availability derived from published vendor observations of one reset day."""


def vendor_availability(observations, vendor_hash, day):
    selected = {}
    for row in observations:
        key = (row.source, row.scope_key)
        if row.status != 'published' or row.cycle.reset_day != day:
            continue
        if key not in selected or row.published_at > selected[key].published_at:
            selected[key] = row

    classes = []
    for index in range(3):
        row = selected.get(('character_vendors', f'class_{index}'))
        if row is None:
            classes.append('missing')
            continue
        vendor = next((v for v in row.vendors.all() if v.vendor_hash == vendor_hash), None)
        classes.append(False if vendor is None else vendor.enabled)

    if any(value is True for value in classes):
        status, reason, scope = 'available', 'character_vendor_enabled', 'account'
    elif all(value is False for value in classes):
        status, reason, scope = 'unavailable', 'all_classes_absent_or_disabled', 'account'
    else:
        public = selected.get(('vendors', 'public'))
        vendor = next((v for v in public.vendors.all() if v.vendor_hash == vendor_hash), None) if public else None
        if vendor is not None and vendor.enabled is False:
            status, reason, scope = 'unavailable', 'public_vendor_disabled', 'public'
        else:
            status, reason, scope = 'unknown', 'incomplete_character_sources', 'account'
    return {'status': status, 'reason': reason, 'scope': scope, 'reset_day': day.isoformat()}
