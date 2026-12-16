# Skills from other repositories, linked next to the skills in skills/.
# Key: a flake input (flake = false) with a skills/<name>/SKILL.md layout.
# Value: the skill folders to take from it. Each name must be unique across all sources.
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
}
