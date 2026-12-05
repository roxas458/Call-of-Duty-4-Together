// Original read-only session display for a private developer test map.
init()
{
    if (isDefined(level.cod4t_probe_started))
        return;

    level.cod4t_probe_started = true;
    level.cod4t_probe_revision = 0;
    level.cod4t_probe_count = -1;
    level thread publish_status();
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
        if (count != level.cod4t_probe_count || ticks >= 5)
        {
            level.cod4t_probe_count = count;
            level.cod4t_probe_revision++;
            ticks = 0;
            iPrintLn("COD4T shared revision: " + level.cod4t_probe_revision + " | participants: " + count);
        }
    }
}
