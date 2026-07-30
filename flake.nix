{
  description = "Development shell for GCSantoto";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    { nixpkgs, ... }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];

      forAllSystems = nixpkgs.lib.genAttrs systems;
    in
    {
      devShells = forAllSystems (
        system:
        let
          pkgs = import nixpkgs {
            inherit system;
          };

          customPython = pkgs.python312.override {
            packageOverrides = pythonFinal: pythonPrevious: {
              inline-snapshot =
                pythonPrevious.inline-snapshot.overridePythonAttrs
                  (_oldAttrs: {
                    doCheck = false;
                  });
            };
          };

          pythonEnv = customPython.withPackages (
            pythonPackages:
            with pythonPackages;
            [
              bcrypt
              fastapi
              httpx
              matplotlib
              openpyxl
              psycopg
              pydantic-settings
              pyjwt
              pytest
              python-docx
              python-multipart
              sqlalchemy
              uvicorn
            ]
          );
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              gcc
              nodejs_22
              pkg-config
              postgresql_16
              pythonEnv
            ];

            env = {
              MPLBACKEND = "Agg";
              PYTHONDONTWRITEBYTECODE = "1";
            };

            shellHook = ''
              export PYTHONPATH="$PWD/backend''${PYTHONPATH:+:$PYTHONPATH}"
              export VITE_API_BASE_URL="''${VITE_API_BASE_URL:-http://localhost:8000/api/v1}"

              export PGHOST="''${PGHOST:-localhost}"
              export PGPORT="''${PGPORT:-5432}"
              export PGUSER="''${PGUSER:-gcsantoto}"
              export PGPASSWORD="''${PGPASSWORD:-gcsantoto_dev_password}"
              export PGDATABASE="''${PGDATABASE:-gcsantoto_public}"

              export PATH="$PWD/frontend/node_modules/.bin:$PATH"

              echo "Entorno de desarrollo gcSantoto publico listo"
            '';
          };
        }
      );
    };
}
