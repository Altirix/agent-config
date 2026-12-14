{
  description = "Owned layer for coding agents: instructions, skills, prompt improvement";

  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-26.11";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (s: f nixpkgs.legacyPackages.${s});
    in
    {
      packages = forAll (pkgs: rec {
        # Installs the whole tree under share/agent-config so the script,
        # lib/, prompt/ and the LiteLLM hook keep their relative paths.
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

      formatter = forAll (pkgs: pkgs.nixpkgs-fmt);
    };
}
