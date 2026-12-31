# Frame generation

Shows a generated picture between every two real ones. Needs Mathdot with `RenderingDevice.screen_set_swap_chain_provider()`, Direct3D 12 and the Forward+ renderer. AMD's library picks its own version: the machine learning one on a Radeon RX 9000, the older one on other cards.

    FrameGeneration.use(get_viewport())          # on; false as the second argument turns it off
    FrameGeneration.give_to(world_environment)   # for every WorldEnvironment of the game
    FrameGeneration.available()                  # and reason(), for the settings screen

The interface is not touched: AMD gets the picture from before it is drawn, and leaves alone what was added.

`src/build.ps1` makes `bin`. `bin/amd_fidelityfx_*.dll` are AMD's signed files, unchanged. `bin/AMD_LICENSE.md` has to go with them, in the finished game too.
