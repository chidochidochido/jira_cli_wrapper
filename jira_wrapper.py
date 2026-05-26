#!/usr/bin/env python3
import os
import sys
import json
import subprocess

CONFIG_PATH = os.path.expanduser("~/.jira-profiles.json")
QUERIES_PATH = os.path.expanduser("~/.jira-queries.json")

def load_config():
    """Loads profiles configuration. Creates a template file if it doesn't exist."""
    if not os.path.exists(CONFIG_PATH):
        template = {
            "default_profile": "work",
            "profiles": {
                "work": {
                    "config_file": "~/.config/jira/work.yml",
                    "api_token": "YOUR_WORK_API_TOKEN_HERE",
                    "auth_type": "bearer",
                    "server": "https://your-domain.atlassian.net"
                },
                "personal": {
                    "config_file": "~/.config/jira/personal.yml",
                    "api_token": "YOUR_PERSONAL_API_TOKEN_HERE",
                    "auth_type": "bearer",
                    "server": "https://your-domain.atlassian.net"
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
    print("  python jira_wrapper.py <profile_name> <jira_commands...>                  (Inline profile)")
    print("  python jira_wrapper.py <profile_name> comment                             (Interactive commenting on issues)")
    print("  python jira_wrapper.py <profile_name> comment <issue_key> [comment_text]  (Inline/interactive comment on issue)")
    print("  python jira_wrapper.py <profile_name> xml <issue_key> [output_file]       (Download issue details in XML format)")
    print("  python jira_wrapper.py <profile_name> xml-all                             (Download XML of all unresolved issues)")
    print("  python jira_wrapper.py <profile_name> -pq \"<query_name>\"                  (Run predefined query)")
    print("  python jira_wrapper.py <profile_name> -pq                                 (Select predefined query from menu)")
    print("  python jira_wrapper.py <jira_commands...>                                (Uses default profile)")
    print("  python jira_wrapper.py --menu <jira_commands...>                         (Select profile via menu)")
    print("  python jira_wrapper.py                                                   (Fully interactive: profile & command menus)")
    print("\nOptions:")
    print("  -m, --menu              Select profile interactively from a menu")
    print("  -pq, --predefined       Run a predefined query from ~/.jira-queries.json")
    print("  -c, comment             Add a comment to an issue interactively/inline")
    print("  -x, xml                 Download ticket contents in XML format using curl")
    print("  -xa, xml-all            Download XML of all unresolved issues for a profile")
    print("  -l, --list, list        List all configured profiles")
    print("  --debug-env <profile>   Debug/print environment variables that will be set for a profile")
    print("  -h, --help, help        Show this help message")
    print("\nConfig Files:")
    print(f"  Profiles: {CONFIG_PATH}")
    print(f"  Queries:  {QUERIES_PATH}")
    print("\nConfigured Profiles:")
    print_profiles(profiles, default_profile, indent="  ")

def select_profile_interactively(profiles):
    """Presents a menu to select a profile interactively."""
    profile_names = list(profiles.keys())
    if not profile_names:
        print("Error: No profiles configured in ~/.jira-profiles.json", file=sys.stderr)
        sys.exit(1)
        
    print("Available Jira Profiles:")
    for idx, name in enumerate(profile_names, 1):
        print(f"  [{idx}] {name}")
        
    while True:
        try:
            choice = input(f"Select profile (1-{len(profile_names)}): ").strip()
            if not choice:
                continue
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(profile_names):
                return profile_names[choice_idx]
            else:
                print(f"Please enter a number between 1 and {len(profile_names)}.")
        except ValueError:
            print("Invalid input. Please enter a number.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(0)

def load_queries(profile_name=None):
    """Loads predefined queries. Creates a template file if it doesn't exist."""
    if not os.path.exists(QUERIES_PATH):
        template = {
            "work": {
                "My Work Open Issues": 'issue list -q "project = WORK AND resolution = Unresolved AND assignee = currentuser()"'
            },
            "personal": {
                "My Personal Tasks": 'issue list -q "resolution = Unresolved AND assignee = currentuser()"'
            },
            "global": {
                "All Open Bugs": 'issue list -q "issuetype = Bug AND status = Open"'
            }
        }
        try:
            with open(QUERIES_PATH, 'w', encoding='utf-8') as f:
                json.dump(template, f, indent=2)
            print(f"Created template predefined queries at: {QUERIES_PATH}")
            print("Please edit this file to configure your predefined commands/queries.")
        except Exception as e:
            print(f"Warning: Could not create template queries file: {e}", file=sys.stderr)
        return template.get(profile_name, {}) if profile_name else template

    try:
        with open(QUERIES_PATH, 'r', encoding='utf-8') as f:
            all_queries = json.load(f)
            
            if not all_queries:
                return {}
                
            # Check if this is the grouped JSON structure (dict of dicts)
            first_val = next(iter(all_queries.values())) if all_queries else None
            if isinstance(first_val, dict):
                profile_queries = all_queries.get(profile_name, {}) if profile_name else {}
                global_queries = all_queries.get("global", {})
                merged = {}
                merged.update(global_queries)
                merged.update(profile_queries)
                return merged
            else:
                # Flat structure (backward compatibility fallback)
                return all_queries
    except Exception as e:
        print(f"Error reading queries file at {QUERIES_PATH}: {e}", file=sys.stderr)
        return {}

def select_query_interactively(queries, profile_name):
    """Presents a menu to select a predefined query interactively."""
    query_names = list(queries.keys())
    if not query_names:
        print(f"Error: No predefined queries configured for profile '{profile_name}' in {QUERIES_PATH}", file=sys.stderr)
        return None
        
    print(f"Available Predefined Queries for profile '{profile_name}':")
    for idx, name in enumerate(query_names, 1):
        print(f"  [{idx}] {name}")
        
    while True:
        try:
            choice = input(f"Select query (1-{len(query_names)}): ").strip()
            if not choice:
                continue
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(query_names):
                return query_names[choice_idx]
            else:
                print(f"Please enter a number between 1 and {len(query_names)}.")
        except ValueError:
            print("Invalid input. Please enter a number.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(0)

def get_issues_for_profile(profile_name, env_vars):
    """Retrieves unresolved issues (key and summary) for the active profile."""
    queries = load_queries(profile_name)
    cmd_args = None
    
    # 1. Search for a query containing "--plain"
    for name, content in queries.items():
        if "--plain" in content:
            import shlex
            cmd_args = shlex.split(content)
            # Remove existing columns/no-headers option if present to avoid duplication
            cmd_args = [arg for arg in cmd_args if not arg.startswith(("--columns", "--no-headers"))]
            cmd_args.extend(["--no-headers", "--columns", "key,summary"])
            break
            
    # 2. Fallback to any query containing "issue list"
    if not cmd_args:
        for name, content in queries.items():
            if "issue list" in content:
                import shlex
                cmd_args = shlex.split(content)
                cmd_args = [arg for arg in cmd_args if not arg.startswith(("--columns", "--no-headers", "--plain"))]
                cmd_args.extend(["--plain", "--no-headers", "--columns", "key,summary"])
                break
                
    # 3. Default fallback if no custom queries exist
    if not cmd_args:
        jql = "resolution = Unresolved AND assignee = currentuser()"
        cmd_args = ["issue", "list", "-q", jql, "--plain", "--no-headers", "--columns", "key,summary"]

    cmd = ["jira"] + cmd_args
    
    env = os.environ.copy()
    env.update(env_vars)
    
    try:
        result = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        lines = result.stdout.strip().split('\n')
        issues = []
        for line in lines:
            if not line.strip():
                continue
            parts = line.split('\t')
            if len(parts) >= 2:
                issues.append({"key": parts[0].strip(), "summary": parts[1].strip()})
            elif len(parts) == 1:
                issues.append({"key": parts[0].strip(), "summary": ""})
        return issues
    except subprocess.CalledProcessError as e:
        if "No result found" in e.stderr:
            return []
        print(f"Error fetching issues: {e.stderr}", file=sys.stderr)
        return []
    except FileNotFoundError:
        print("Error: The 'jira' executable was not found in your system PATH.", file=sys.stderr)
        sys.exit(127)

def add_comment_interactively(profile_name, env_vars, issue_key=None):
    """Retrieves issues, presents them in a menu, prompts for a comment, and runs the add comment CLI command."""
    if not issue_key:
        print("Fetching unresolved issues...")
        issues = get_issues_for_profile(profile_name, env_vars)
        
        if not issues:
            print(f"No unresolved issues found for profile '{profile_name}'.")
            return
            
        print(f"\nSelect an issue to comment on ({profile_name}):")
        for idx, issue in enumerate(issues, 1):
            print(f"  [{idx}] {issue['key']} - {issue['summary']}")
            
        selected_issue = None
        while True:
            try:
                choice = input(f"Enter choice (1-{len(issues)}): ").strip()
                if not choice:
                    continue
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(issues):
                    selected_issue = issues[choice_idx]
                    break
                else:
                    print(f"Please enter a number between 1 and {len(issues)}.")
            except ValueError:
                print("Invalid input. Please enter a number.")
            except (KeyboardInterrupt, EOFError):
                print("\nOperation cancelled.")
                return
        issue_key = selected_issue['key']
        issue_summary = selected_issue['summary']
        print(f"\nSelected Issue: {issue_key} ({issue_summary})")
    else:
        print(f"\nTarget Issue: {issue_key}")
    
    try:
        print("Enter comment to add (Press Ctrl+Z then Enter on a new line to submit):")
        comment = sys.stdin.read().strip()
        if not comment:
            print("Comment cannot be empty. Cancelled.")
            return
    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        return

    print(f"Adding comment to {issue_key}...")
    jira_args = ["issue", "comment", "add", issue_key, comment]
    execute_jira(jira_args, env_vars)

def download_xml(profile_name, issue_key, output_file, profile_data):
    """Downloads ticket contents in XML format using curl."""
    server = profile_data.get("server")
    if not server:
        print(f"Error: No 'server' URL configured for profile '{profile_name}' in ~/.jira-profiles.json", file=sys.stderr)
        print("Please edit the configuration and add a 'server' key (e.g. \"server\": \"https://jira.company.com\").", file=sys.stderr)
        sys.exit(1)
        
    api_token = profile_data.get("api_token")
    auth_type = profile_data.get("auth_type", "bearer")
    
    if not api_token:
        print(f"Error: No 'api_token' configured for profile '{profile_name}' in ~/.jira-profiles.json", file=sys.stderr)
        sys.exit(1)
        
    # Standardize server URL (remove trailing slash)
    server = server.rstrip("/")
    url = f"{server}/si/jira.issueviews:issue-xml/{issue_key}/{issue_key}.xml"
    
    # Formulate curl command
    cmd = ["curl", "-sL", url]
    
    if auth_type == "bearer":
        cmd.extend(["-H", f"Authorization: Bearer {api_token}"])
    else:
        # Prompt for username if not found in profile
        username = profile_data.get("username")
        if not username:
            try:
                username = input("Enter Jira username/email: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nOperation cancelled.")
                sys.exit(0)
        cmd.extend(["-u", f"{username}:{api_token}"])
        
    cmd.extend(["-o", output_file])
    
    print(f"Downloading XML for {issue_key} from {server}...")
    try:
        subprocess.run(cmd, check=True)
        print(f"Successfully downloaded ticket to {output_file}")
    except subprocess.CalledProcessError as e:
        print(f"Error executing curl to download XML: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("Error: The 'curl' executable was not found in your system PATH.", file=sys.stderr)
        sys.exit(127)

def download_xml_interactively(profile_name, env_vars, profile_data):
    """Retrieves issues, presents them in a menu, prompts for output file, and downloads XML."""
    print("Fetching unresolved issues...")
    issues = get_issues_for_profile(profile_name, env_vars)
    
    if not issues:
        print(f"No unresolved issues found for profile '{profile_name}'.")
        return
        
    print(f"\nSelect an issue to download XML ({profile_name}):")
    for idx, issue in enumerate(issues, 1):
        print(f"  [{idx}] {issue['key']} - {issue['summary']}")
        
    selected_issue = None
    while True:
        try:
            choice = input(f"Enter choice (1-{len(issues)}): ").strip()
            if not choice:
                continue
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(issues):
                selected_issue = issues[choice_idx]
                break
            else:
                print(f"Please enter a number between 1 and {len(issues)}.")
        except ValueError:
            print("Invalid input. Please enter a number.")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            return

    issue_key = selected_issue['key']
    default_output = f"{issue_key}.xml"
    
    try:
        output_file = input(f"Enter destination filename (default: {default_output}): ").strip()
        if not output_file:
            output_file = default_output
    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled.")
        return

    download_xml(profile_name, issue_key, output_file, profile_data)

def download_all_xml(profile_name, env_vars, profile_data):
    """Retrieves all unresolved issues and downloads their XML files."""
    print("Fetching unresolved issues...")
    issues = get_issues_for_profile(profile_name, env_vars)
    
    if not issues:
        print(f"No unresolved issues found for profile '{profile_name}'.")
        return
        
    print(f"\nFound {len(issues)} unresolved issues for profile '{profile_name}'. Starting download...")
    success_count = 0
    
    for idx, issue in enumerate(issues, 1):
        key = issue['key']
        dest = f"{key}.xml"
        print(f"[{idx}/{len(issues)}] ", end="")
        try:
            server = profile_data.get("server")
            if not server:
                print(f"Error: No 'server' URL configured for profile '{profile_name}' in ~/.jira-profiles.json", file=sys.stderr)
                return
                
            api_token = profile_data.get("api_token")
            auth_type = profile_data.get("auth_type", "bearer")
            
            if not api_token:
                print(f"Error: No 'api_token' configured for profile '{profile_name}' in ~/.jira-profiles.json", file=sys.stderr)
                return
                
            server = server.rstrip("/")
            url = f"{server}/si/jira.issueviews:issue-xml/{key}/{key}.xml"
            
            cmd = ["curl", "-sL", url]
            if auth_type == "bearer":
                cmd.extend(["-H", f"Authorization: Bearer {api_token}"])
            else:
                username = profile_data.get("username")
                if not username:
                    username = ""
                cmd.extend(["-u", f"{username}:{api_token}"])
            cmd.extend(["-o", dest])
            
            subprocess.run(cmd, check=True)
            print(f"Successfully downloaded {key} -> {dest}")
            success_count += 1
        except Exception as e:
            print(f"Failed to download {key}: {e}", file=sys.stderr)
            
    print(f"\nCompleted: Successfully downloaded {success_count}/{len(issues)} XML files.")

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
    if args and args[0] in ("-h", "--help", "help"):
        print_usage(profiles, default_profile)
        sys.exit(0)

    # List command
    if args and args[0] in ("-l", "--list", "list"):
        print_profiles(profiles, default_profile)
        sys.exit(0)

    # Debug env command
    if args and args[0] == "--debug-env":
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

    # Check for interactive menu request
    interactive_profile = False
    if args and args[0] in ("--menu", "-m"):
        interactive_profile = True
        args = args[1:]

    # If no arguments are provided, trigger fully interactive mode (profile + command/query/comment/xml)
    if not args and not interactive_profile:
        profile_name = select_profile_interactively(profiles)
        print(f"Selected profile: {profile_name}")
        
        profile_data = profiles[profile_name]
        env_vars = get_env_vars_for_profile(profile_data)

        print("Choose command type:")
        print("  [1] Enter command arguments manually")
        print("  [2] Run a predefined query")
        print("  [3] Add a comment to an issue interactively")
        print("  [4] Download issue XML interactively")
        print("  [5] Download XML of all unresolved issues")
        while True:
            try:
                cmd_type = input("Select choice (1-5): ").strip()
                if cmd_type == "1":
                    cmd_input = input("Enter Jira command (e.g. 'issue list'): ").strip()
                    if not cmd_input:
                        print("No command entered. Exiting.")
                        sys.exit(0)
                    import shlex
                    jira_args = shlex.split(cmd_input)
                    break
                elif cmd_type == "2":
                    queries = load_queries(profile_name)
                    selected_query = select_query_interactively(queries, profile_name)
                    if not selected_query:
                        sys.exit(1)
                    query_content = queries[selected_query]
                    import shlex
                    if isinstance(query_content, list):
                        jira_args = query_content
                    else:
                        jira_args = shlex.split(query_content)
                    break
                elif cmd_type == "3":
                    add_comment_interactively(profile_name, env_vars)
                    sys.exit(0)
                elif cmd_type == "4":
                    download_xml_interactively(profile_name, env_vars, profile_data)
                    sys.exit(0)
                elif cmd_type == "5":
                    download_all_xml(profile_name, env_vars, profile_data)
                    sys.exit(0)
            except (KeyboardInterrupt, EOFError):
                print("\nOperation cancelled.")
                sys.exit(0)
    elif interactive_profile:
        profile_name = select_profile_interactively(profiles)
        print(f"Selected profile: {profile_name}")
        
        profile_data = profiles[profile_name]
        env_vars = get_env_vars_for_profile(profile_data)

        # If there are arguments after --menu, check if it's -pq or a normal command
        if args:
            jira_args = args
        else:
            print("Choose command type:")
            print("  [1] Enter command arguments manually")
            print("  [2] Run a predefined query")
            print("  [3] Add a comment to an issue interactively")
            print("  [4] Download issue XML interactively")
            print("  [5] Download XML of all unresolved issues")
            while True:
                try:
                    cmd_type = input("Select choice (1-5): ").strip()
                    if cmd_type == "1":
                        cmd_input = input("Enter Jira command (e.g. 'issue list'): ").strip()
                        if not cmd_input:
                            print("No command entered. Exiting.")
                            sys.exit(0)
                        import shlex
                        jira_args = shlex.split(cmd_input)
                        break
                    elif cmd_type == "2":
                        queries = load_queries(profile_name)
                        selected_query = select_query_interactively(queries, profile_name)
                        if not selected_query:
                            sys.exit(1)
                        query_content = queries[selected_query]
                        import shlex
                        if isinstance(query_content, list):
                            jira_args = query_content
                        else:
                            jira_args = shlex.split(query_content)
                        break
                    elif cmd_type == "3":
                        add_comment_interactively(profile_name, env_vars)
                        sys.exit(0)
                    elif cmd_type == "4":
                        download_xml_interactively(profile_name, env_vars, profile_data)
                        sys.exit(0)
                    elif cmd_type == "5":
                        download_all_xml(profile_name, env_vars, profile_data)
                        sys.exit(0)
                except (KeyboardInterrupt, EOFError):
                    print("\nOperation cancelled.")
                    sys.exit(0)
    else:
        # Determine profile and commands inline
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

    # Route comment command
    if jira_args and jira_args[0] in ("comment", "-c"):
        if len(jira_args) >= 3:
            issue_key = jira_args[1]
            comment = " ".join(jira_args[2:])
            print(f"Adding comment to {issue_key}...")
            execute_jira(["issue", "comment", "add", issue_key, comment], env_vars)
        elif len(jira_args) == 2:
            add_comment_interactively(profile_name, env_vars, issue_key=jira_args[1])
            sys.exit(0)
        else:
            add_comment_interactively(profile_name, env_vars)
            sys.exit(0)

    # Route XML download command
    if jira_args and jira_args[0] in ("xml", "-x"):
        if len(jira_args) < 2:
            try:
                issue_key = input("Enter Jira issue key (e.g. SRR630GM17-26626): ").strip()
                if not issue_key:
                    print("Issue key cannot be empty. Exiting.")
                    sys.exit(1)
            except (KeyboardInterrupt, EOFError):
                print("\nOperation cancelled.")
                sys.exit(0)
            output_file = f"{issue_key}.xml"
        else:
            issue_key = jira_args[1]
            output_file = jira_args[2] if len(jira_args) > 2 else f"{issue_key}.xml"
            
        download_xml(profile_name, issue_key, output_file, profile_data)
        sys.exit(0)

    # Route Bulk XML download command
    if jira_args and jira_args[0] in ("xml-all", "-xa"):
        download_all_xml(profile_name, env_vars, profile_data)
        sys.exit(0)

    # Process predefined query if requested via -pq or --predefined
    if jira_args and jira_args[0] in ("-pq", "--predefined"):
        queries = load_queries(profile_name)
        if len(jira_args) > 1:
            query_name = jira_args[1]
            if query_name in queries:
                query_content = queries[query_name]
                import shlex
                if isinstance(query_content, list):
                    jira_args = query_content
                else:
                    jira_args = shlex.split(query_content)
            else:
                print(f"Error: Predefined query '{query_name}' not found for profile '{profile_name}' in {QUERIES_PATH}", file=sys.stderr)
                selected_query = select_query_interactively(queries, profile_name)
                if selected_query:
                    query_content = queries[selected_query]
                    import shlex
                    if isinstance(query_content, list):
                        jira_args = query_content
                    else:
                        jira_args = shlex.split(query_content)
                else:
                    sys.exit(1)
        else:
            selected_query = select_query_interactively(queries, profile_name)
            if selected_query:
                query_content = queries[selected_query]
                import shlex
                if isinstance(query_content, list):
                    jira_args = query_content
                else:
                    jira_args = shlex.split(query_content)
            else:
                sys.exit(1)

    execute_jira(jira_args, env_vars)

if __name__ == "__main__":
    main()
