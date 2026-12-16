{
  description = "Owned layer for coding agents: instructions, skills, prompt improvement";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.11";
    # Upstream skills. upstream-skills.nix selects which ones are used.
    # git+https, not github:, so a lock update works where only git reads reach GitHub.
    agent-skills = {
      url = "git+https://github.com/addyosmani/agent-skills?shallow=1";
      flake = false;
    };
    ui-ux-pro-max = {
      url = "git+https://github.com/nextlevelbuilder/ui-ux-pro-max-skill?shallow=1";
      flake = false;
    };
  };

  outputs = inputs@{ self, nixpkgs, ... }:
    let
      inherit (nixpkgs) lib;
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: lib.genAttrs systems (s: f nixpkgs.legacyPackages.${s});

      dirs = path: lib.attrNames (lib.filterAttrs (_: t: t == "directory") (builtins.readDir path));

      own = map (name: { inherit name; value = "${self}/skills/${name}"; }) (dirs ./skills);

      # A source is a list of names (in skills/) or { dir; names; } for another folder.
      upstream = lib.concatLists (lib.mapAttrsToList
        (input: source:
          let
            dir = source.dir or "skills";
            names = if lib.isList source then source else source.names;
          in
          map
            (name:
              let path = "${inputs.${input}}/${dir}/${name}"; in
              if builtins.pathExists "${path}/SKILL.md" then { inherit name; value = path; }
              else throw "upstream-skills.nix: ${input} has no ${dir}/${name}/SKILL.md")
            names)
        (import ./upstream-skills.nix));

      entries = own ++ upstream;
      duplicates = lib.unique (lib.filter
        (name: lib.count (e: e.name == name) entries > 1)
        (map (e: e.name) entries));
    in
    {
      # Skill name to store path: this repo's skills/ and the upstream ones.
      # Plain paths, so a consumer can read the list at evaluation without a build.
      lib.skills =
        if duplicates == [ ] then lib.listToAttrs entries
        else throw "skills: name used more than once: ${lib.concatStringsSep ", " duplicates}";

      packages = forAll (pkgs: rec {
        # Installs the whole tree under share/agent-config so the script,
        # lib/ and prompt/ keep their relative paths.
        enhance-prompt = pkgs.stdenvNoCC.mkDerivation {
          pname = "enhance-prompt";
          version = "0.1.0";
          src = self;
          nativeBuildInputs = [ pkgs.makeWrapper ];
          buildInputs = [ pkgs.python3 ];
          dontBuild = true;
          installPhase = ''
            root=$out/share/agent-config
            mkdir -p $root $out/bin
            cp -r bin lib prompt adapters skills AGENTS.md $root/
            patchShebangs $root/bin
            makeWrapper $root/bin/enhance-prompt $out/bin/enhance-prompt \
              --set-default AGENT_CONFIG_DIR $root
          '';
          meta.mainProgram = "enhance-prompt";
        };
        default = enhance-prompt;
      });

      # `nix flake check` runs all of these, locally and in CI (.github/workflows/checks.yml).
      checks = forAll (pkgs: {
        # Builds the package. Without this, flake check only evaluates it.
        enhance-prompt = self.packages.${pkgs.stdenv.hostPlatform.system}.enhance-prompt;

        # The stdlib tests. They start servers on 127.0.0.1 and run bin/enhance-prompt, both work in the sandbox.
        tests = pkgs.runCommand "enhance-prompt-tests" { nativeBuildInputs = [ pkgs.python3 ]; } ''
          cp -r ${self} src
          chmod -R u+w src
          patchShebangs src/bin
          python3 -I src/tests/test_enhance.py
          touch $out
        '';

        # Each skill's front matter must name its own folder (Agent Skills rule).
        skills = pkgs.runCommand "skills-check" { } (lib.concatStrings (lib.mapAttrsToList
          (name: path: ''
            grep -qx 'name: ${name}' ${path}/SKILL.md \
              || { echo "${path}/SKILL.md: front matter does not say name: ${name}"; exit 1; }
          '')
          self.lib.skills) + ''
          touch $out
        '');
      });

      formatter = forAll (pkgs: pkgs.nixpkgs-fmt);
    };
}
