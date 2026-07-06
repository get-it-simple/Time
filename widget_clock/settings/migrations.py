import logging

from widget_clock.settings.schema import CURRENT_VERSION

logger = logging.getLogger(__name__)

MIGRATIONS: dict[int, callable] = {}


def migrate(data: dict) -> dict:
    version = data.get("version", 0)

    if version > CURRENT_VERSION:
        logger.warning(
            "Settings file version %s is newer than supported version %s; loading without changes",
            version,
            CURRENT_VERSION,
        )
        return data

    while version < CURRENT_VERSION:
        migration = MIGRATIONS.get(version)
        if migration is None:
            break
        data = migration(data)
        version = data.get("version", version + 1)

    return data
