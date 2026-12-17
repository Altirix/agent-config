# Skills from other repositories, linked next to the skills in skills/.
# Key: a flake input (flake = false).
# Value: the skill folders to take from its skills/, or { dir = "<folder>"; names = [ ... ]; } for another folder.
# Each name must be unique across all sources.
# Take a skill only if AGENTS.md, skills/ or another listed skill does not already cover it.
{
  # github:addyosmani/agent-skills, MIT licence.
  # Left out: incremental-implementation (AGENTS.md "small, focused changes", with planning and TDD),
  # interview-me (spec-driven-development covers unclear requirements).
  agent-skills = [
    "spec-driven-development"
    "planning-and-task-breakdown"
    "test-driven-development"
    "debugging-and-error-recovery"
    "source-driven-development"
    "security-and-hardening"
  ];

  # github:nextlevelbuilder/ui-ux-pro-max-skill, MIT licence. Its scripts need python3 on PATH (stdlib only).
  # Left out: brand, banner-design, slides, design, design-system, ui-styling (marketing and slides, not UI code).
  ui-ux-pro-max = {
    dir = ".claude/skills";
    names = [ "ui-ux-pro-max" ];
  };
}
