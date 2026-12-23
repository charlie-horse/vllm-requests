# Evaluates nixosModules.default on a minimal system with a stand-in vllm
# unit. Builds only a text file of the unit, never vLLM.
{
  self,
  nixpkgs,
  pkgs,
}:
let
  inherit (pkgs) lib;
  evalHost =
    extra:
    (nixpkgs.lib.nixosSystem {
      modules = [
        self.nixosModules.default
        extra
        {
          nixpkgs.hostPlatform = "x86_64-linux";
          boot.loader.grub.enable = false;
          fileSystems."/" = {
            device = "none";
            fsType = "tmpfs";
          };
          system.stateVersion = "26.05";
          systemd.services.vllm = {
            environment.VLLM_PLUGINS = "sm70,requests";
            serviceConfig.ExecStart = "/bin/true";
          };
        }
      ];
    }).config;
  on = evalHost {
    services.vllm-requests = {
      enable = true;
      tokenFile = "/run/secrets/vllm-requests-token";
    };
  };
  off = evalHost { };
  svc = on.systemd.services.vllm;
  failed = c: lib.filter (a: !a.assertion) c.assertions;
  noPlugin = evalHost {
    services.vllm-requests = {
      enable = true;
      tokenFile = "/x";
    };
    systemd.services.vllm.environment.VLLM_PLUGINS = lib.mkForce "sm70";
  };
  plugin = self.packages.x86_64-linux.default;
in
assert lib.assertMsg (svc.environment.PYTHONPATH == "${plugin}") "plugin not on PYTHONPATH";
assert lib.assertMsg (svc.environment.VLLM_REQUESTS_TOKEN_FILE == "%d/vllm-requests-token")
  "token file env not set";
assert lib.assertMsg (
  svc.serviceConfig.LoadCredential == [ "vllm-requests-token:/run/secrets/vllm-requests-token" ]
) "token credential not loaded";
assert lib.assertMsg (failed on == [ ]) "an assertion fails when VLLM_PLUGINS names requests";
assert lib.assertMsg (failed noPlugin != [ ]) "no assertion fails without `requests` in VLLM_PLUGINS";
assert lib.assertMsg (!(off.systemd.services.vllm.environment ? VLLM_REQUESTS_TOKEN_FILE))
  "the module changes the unit while disabled";
pkgs.writeText "vllm-requests-module-check" (
  builtins.unsafeDiscardStringContext on.systemd.units."vllm.service".text
)
