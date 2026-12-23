# The plugin as a plain directory for vLLM's PYTHONPATH:
#   $out/vllm_requests/                     the package, incl. page.html
#   $out/vllm_requests-<ver>.dist-info/     METADATA + entry_points.txt
# Name, version and entry points are read from ../pyproject.toml.
# It has no dependencies of its own; vLLM's environment provides FastAPI.
{ pkgs, src }:
let
  meta = (builtins.fromTOML (builtins.readFile ../pyproject.toml)).project;
  eps = meta.entry-points."vllm.endpoint_plugins";
  epLines = builtins.concatStringsSep "\n" (
    pkgs.lib.mapAttrsToList (name: value: "${name} = ${value}") eps
  );
in
pkgs.runCommand "vllm-requests-${meta.version}" { } ''
  mkdir -p $out
  cp -r ${src}/vllm_requests $out/
  di=$out/vllm_requests-${meta.version}.dist-info
  mkdir -p $di
  printf 'Metadata-Version: 2.1\nName: ${meta.name}\nVersion: ${meta.version}\n' > $di/METADATA
  printf '[vllm.endpoint_plugins]\n${epLines}\n' > $di/entry_points.txt
  test -f $out/vllm_requests/page.html
''
