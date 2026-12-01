"""Artwork-specific sample behavior, registered outside the timeline engine."""
from poc.refinement import anchored_plumes

from .motion import BEHAVIORS, Behavior, fields, register

def install():
    if "authored-plumes" not in BEHAVIORS:
        register("authored-plumes",Behavior(("shapes",),fields(amplitude=(2.4,0,4)),
                 lambda t,p,_:{"shapes":anchored_plumes(t,p["amplitude"])},("vector",)))

