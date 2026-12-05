// Original, minimal shared-state display for a private developer test map.
// No gameplay changes, external network calls, or game asset dependencies.
init()
{
    if (isDefined(level.cod4t_probe_started))
        return;

    level.cod4t_probe_started = true;
    level.cod4t_probe_revision = 0;
    level thread publish_status();
}

publish_status()
{
    level endon("game_ended");

    for (;;)
    {
        wait 5;
        level.cod4t_probe_revision++;
        // The server owns the counter; the same message is sent to clients.
        iPrintLn("COD4T shared revision: " + level.cod4t_probe_revision);
    }
}
