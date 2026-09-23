def reset_manifest_store(store):
    """Clear only the exclusive Django test database's unmanaged Manifest tables."""
    store.connection.execute(
        """TRUNCATE stage_row, change_event, presence, revision, capture_source,
                  catalog_pointer, capture, import_phase, import_run RESTART IDENTITY CASCADE"""
    )
    store.connection.commit()
