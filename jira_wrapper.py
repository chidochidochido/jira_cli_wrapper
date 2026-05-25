#!/usr/bin/env python3
import os
import sys
import json
import subprocess

CONFIG_PATH = os.path.expanduser("~/.jira-profiles.json")

def load_config():
    """Loads profiles configuration. Creates a template file if it doesn't exist."""
    if not os.path.exists(CONFIG_PATH):
        template = {
            "default_profile": "work",
            "profiles": {
                "work": {
                    "config_file": "~/.config/jira/work.yml",
                    "api_token": "YOUR_WORK_API_TOKEN_HERE",
                    "auth_type": "bearer"
                },
                "personal": {
                    "config_file": "~/.config/jira/personal.yml",
                    "api_token": "YOUR_PERSONAL_API_TOKEN_HERE",
                    "auth_type": "bearer"
                }
            }
        }
        try:
            os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
            with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
                json.dump(template, f, indent=2)
            print(f"Created template profile configuration at: {CONFIG_PATH}")
            print("Please edit this file to configure your profiles and API tokens.")
        except Exception as e:
            print(f"Warning: Could not create template config file: {e}", file=sys.stderr)
        return template

    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading configuration file at {CONFIG_PATH}: {e}", file=sys.stderr)
        sys.exit(1)

def get_env_vars_for_profile(profile_data):
    """Prepares the environment variables dictionary for a given profile."""
    env_vars = {}
    
    config_file = profile_data.get("config_file")
    if config_file:
        # Expand user directories (e.g. ~) and resolve absolute path
        config_file = os.path.expanduser(config_file)
        config_file = os.path.abspath(config_file)
        env_vars["JIRA_CONFIG_FILE"] = config_file
        
    api_token = profile_data.get("api_token")
    if api_token:
        env_vars["JIRA_API_TOKEN"] = api_token
        
    auth_type = profile_data.get("auth_type", "bearer")
    if auth_type:
        env_vars["JIRA_AUTH_TYPE"] = auth_type
        
    return env_vars

def print_profiles(profiles, default_profile, indent=""):
    """Prints all configured profiles."""
    if not profiles:
        print(f"{indent}No profiles configured in {CONFIG_PATH}")
        return
    for name, data in profiles.items():
        is_default = " (default)" if name == default_profile else ""
        print(f"{indent}- {name}{is_default}")
        config_file = data.get("config_file", "Not specified")
        auth_type = data.get("auth_type", "bearer")
        print(f"{indent}  Config File: {config_file}")
        print(f"{indent}  Auth Type:   {auth_type}")

def print_usage(profiles, default_profile):
    """Prints help information and usage instructions."""
    print("Jira CLI Profile Wrapper")
    print("========================")
    print("Wraps the 'jira' CLI command, dynamically setting environment variables for different profiles.")
    print("\nUsage:")
    print("  python jira_wrapper.py <profile_name> <jira_commands...>")
    print("  python jira_wrapper.py <jira_commands...> (uses default profile)")
    print("\nOptions:")
    print("  -l, --list, list        List all configured profiles")
    print("  --debug-env <profile>   Debug/print environment variables that will be set for a profile")
    print("  -h, --help, help        Show this help message")
    print("\nConfig File:")
    print(f"  {CONFIG_PATH}")
    print("\nConfigured Profiles:")
    print_profiles(profiles, default_profile, indent="  ")

def execute_jira(jira_args, extra_env):
    """Executes the jira CLI subprocess with the injected environment variables."""
    # Copy current environment and overlay our profile variables
    env = os.environ.copy()
    env.update(extra_env)

    cmd = ["jira"] + jira_args

    try:
        # Run subprocess forwarding inputs/outputs
        result = subprocess.run(cmd, env=env, shell=False)
        sys.exit(result.returncode)
    except FileNotFoundError:
        print("Error: The 'jira' executable was not found in your system PATH.", file=sys.stderr)
        print("Please ensure that Jira CLI (ankitpokhrel/jira-cli) is installed and available in PATH.", file=sys.stderr)
        print(f"We planned to execute: {' '.join(cmd)}", file=sys.stderr)
        sys.exit(127)
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"Error executing command: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    config = load_config()
    profiles = config.get("profiles", {})
    default_profile = config.get("default_profile", "")

    args = sys.argv[1:]

    # Help command
    if not args or args[0] in ("-h", "--help", "help"):
        print_usage(profiles, default_profile)
        sys.exit(0)

    # List command
    if args[0] in ("-l", "--list", "list"):
        print_profiles(profiles, default_profile)
        sys.exit(0)

    # Debug env command
    if args[0] == "--debug-env":
        if len(args) < 2:
            print("Error: --debug-env requires a profile name.", file=sys.stderr)
            print("Usage: python jira_wrapper.py --debug-env <profile_name>", file=sys.stderr)
            sys.exit(1)
        profile_name = args[1]
        if profile_name not in profiles:
            print(f"Error: Profile '{profile_name}' not found in configuration.", file=sys.stderr)
            print_profiles(profiles, default_profile)
            sys.exit(1)
        
        env_vars = get_env_vars_for_profile(profiles[profile_name])
        print(f"Environment variables for profile '{profile_name}':")
        for k, v in env_vars.items():
            # Mask API token for safety in output
            val = v
            if k == "JIRA_API_TOKEN" and len(v) > 8:
                val = v[:4] + "..." + v[-4:]
            print(f"  {k} = {val}")
        sys.exit(0)

    # Determine profile and commands
    first_arg = args[0]
    
    if first_arg in profiles:
        profile_name = first_arg
        jira_args = args[1:]
    else:
        # If first argument is not a known profile, check if a default profile is set
        if default_profile and default_profile in profiles:
            profile_name = default_profile
            jira_args = args
        else:
            print(f"Error: Command starts with '{first_arg}', which is not a recognized profile name,", file=sys.stderr)
            print("and no valid default profile is configured.", file=sys.stderr)
            print_profiles(profiles, default_profile)
            sys.exit(1)

    profile_data = profiles[profile_name]
    env_vars = get_env_vars_for_profile(profile_data)

    execute_jira(jira_args, env_vars)

if __name__ == "__main__":
    main()
