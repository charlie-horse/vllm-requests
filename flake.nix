{
  description = "vLLM endpoint plugin: list and cancel running requests, with a web page";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs =
    { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      plugin = import ./nix/package.nix { inherit pkgs; src = self; };
    in
    {
      # A directory to put on vLLM's PYTHONPATH (layout: nix/package.nix).
      packages.${system} = {
        default = plugin;
        vllm-requests = plugin;
      };

      # services.vllm-requests (nix/module.nix).
      nixosModules.default = import ./nix/module.nix { inherit self; };

      checks.${system} = {
        package = plugin;
        module = import ./nix/module-check.nix { inherit self nixpkgs pkgs; };
        # Python finds the entry point vLLM loads, from the package alone.
        entry-point = pkgs.runCommand "vllm-requests-entry-point" { } ''
          PYTHONPATH=${plugin} ${pkgs.python3}/bin/python -I -c '
          import sys
          sys.path.insert(0, "${plugin}")
          from importlib.metadata import entry_points
          (ep,) = entry_points(group="vllm.endpoint_plugins", name="requests")
          assert ep.value == "vllm_requests.plugin:RequestsPlugin", ep.value
          '
          touch $out
        '';
      };

      formatter.${system} = pkgs.nixfmt;
    };
}
