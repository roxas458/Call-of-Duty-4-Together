// Original neutral state experiment for a private developer test map.
// Logical indicators only; no physical entities or gameplay changes.
init()
{
    if (isDefined(level.cod4t_probe_started))
        return;

    level.cod4t_probe_started = true;
    level.cod4t_probe_revision = 0;
    level.cod4t_probe_count = -1;
    level.cod4t_world_revision = 0;
    level.cod4t_world_indicator = 0;
    level thread publish_status();
}

advance_world()
{
    // One level-owned logical indicator index, not separate client counters.
    level.cod4t_world_indicator++;
    if (level.cod4t_world_indicator > 2)
        level.cod4t_world_indicator = 0;

    level.cod4t_world_revision++;
}

publish_status()
{
    level endon("game_ended");

    ticks = 0;
    for (;;)
    {
        wait 1;
        if (!isDefined(level.players))
            continue;

        count = level.players.size;
        ticks++;
        if (ticks >= 5)
            advance_world();

        if (count != level.cod4t_probe_count || ticks >= 5)
        {
            level.cod4t_probe_count = count;
            level.cod4t_probe_revision++;
            ticks = 0;
            // Publish a complete snapshot, including for participants joining late.
            iPrintLn("COD4T shared revision: " + level.cod4t_probe_revision + " | participants: " + count + " | world: " + level.cod4t_world_revision + " | indicator: " + level.cod4t_world_indicator);
        }
    }
}
