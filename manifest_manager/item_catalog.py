"""Rebuildable equipment metadata. Publication owns the surrounding transaction."""


def index_item_catalog(connection, lower=None, upper=None):
    if not connection.execute("SELECT to_regclass('public_item_catalog') AS name").fetchone()['name']:
        return 0
    if lower is None:
        scope = "JOIN pending_change d ON d.locale=r.locale AND d.type=r.type AND d.key=r.key AND d.digest=r.digest"
        condition, params = "d.kind IN ('added','modified','reappeared')", ()
    else:
        scope, condition, params = '', 'r.id>%s AND r.id<=%s', (lower, upper)
    # Keep JSON in revision. This small projection never stores authenticated data.
    return connection.execute("""
        INSERT INTO public_item_catalog
          (revision_id,locale,key,name,item_type,subtype,tier,tier_name,class_type,damage_type,slot,type_name,icon,image)
        SELECT r.id,r.locale,r.key,r.body#>>'{displayProperties,name}',
          CASE WHEN r.body->'itemCategoryHashes' @> '[1]' THEN 3
               WHEN r.body->'itemCategoryHashes' @> '[20]' THEN 2
               ELSE (r.body->>'itemType')::int END,
          CASE WHEN r.body->>'itemSubType' ~ '^[0-9]{1,3}$' THEN (r.body->>'itemSubType')::int ELSE 0 END,
          CASE WHEN r.body#>>'{inventory,tierType}' ~ '^[0-9]{1,3}$' THEN (r.body#>>'{inventory,tierType}')::int ELSE 0 END,
          coalesce(r.body#>>'{inventory,tierTypeName}',''),
          CASE WHEN r.body->>'classType' IN ('0','1','2','3') THEN (r.body->>'classType')::int ELSE 3 END,
          CASE WHEN r.body->>'defaultDamageType' IN ('1','2','3','4','6','7') THEN (r.body->>'defaultDamageType')::int ELSE 0 END,
          CASE WHEN r.body#>>'{equippingBlock,equipmentSlotTypeHash}' ~ '^[0-9]{1,10}$'
               THEN r.body#>>'{equippingBlock,equipmentSlotTypeHash}' ELSE '' END,
          coalesce(r.body->>'itemTypeDisplayName',''),
          coalesce(r.body#>>'{displayProperties,icon}',''),coalesce(r.body->>'screenshot','')
        FROM revision r """ + scope + """
        WHERE """ + condition + """ AND r.type='DestinyInventoryItemDefinition'
          AND r.body->>'equippable'='true'
          AND coalesce(r.body->>'redacted','false')<>'true'
          AND btrim(coalesce(r.body#>>'{displayProperties,name}',''))<>''
          AND (r.body->'itemCategoryHashes' @> '[1]' OR r.body->'itemCategoryHashes' @> '[20]'
               OR r.body->>'itemType' IN ('2','3'))
        ON CONFLICT (revision_id) DO NOTHING
        """, params).rowcount
