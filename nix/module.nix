# NixOS module: turns the plugin on for an existing vLLM systemd service.
# Options and their use: docs/usage.md#nixos-module.
{ self }:
{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.services.vllm-requests;
  plugin = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
  credName = "vllm-requests-token";
  plugins = lib.splitString "," (config.systemd.services.${cfg.unit}.environment.VLLM_PLUGINS or "");
in
{
  options.services.vllm-requests = {
    enable = lib.mkEnableOption "the vllm-requests page at /admin/requests";
    unit = lib.mkOption {
      type = lib.types.str;
      default = "vllm";
      description = "Name of the systemd service that runs `vllm serve`.";
    };
    tokenFile = lib.mkOption {
      type = lib.types.str;
      description = "File holding the admin token, read as a systemd credential.";
    };
  };

  config = lib.mkIf cfg.enable {
    assertions = [
      {
        assertion = lib.elem "requests" plugins;
        message = "services.vllm-requests: VLLM_PLUGINS of ${cfg.unit}.service must name `requests`.";
      }
    ];
    systemd.services.${cfg.unit} = {
      # The vLLM wrapper prefixes its own PYTHONPATH, so this entry follows it.
      environment = {
        PYTHONPATH = "${plugin}";
        VLLM_REQUESTS_TOKEN_FILE = "%d/${credName}";
      };
      serviceConfig.LoadCredential = [ "${credName}:${cfg.tokenFile}" ];
    };
  };
}
