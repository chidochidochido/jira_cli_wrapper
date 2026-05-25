# Jira CLI Profile Wrapper

A simple Python wrapper for the [Jira CLI (by Ankit Pokhrel)](https://github.com/ankitpokhrel/jira-cli) that enables seamless switching between multiple Jira servers by dynamically managing the required environment variables:
*   `JIRA_CONFIG_FILE`
*   `JIRA_API_TOKEN`
*   `JIRA_AUTH_TYPE`

---

## How It Works

`jira_wrapper.py` reads server profiles defined in a JSON file (`~/.jira-profiles.json`). When you run a command:
1. It intercepts the first argument. If it matches a profile name (e.g., `work` or `personal`), it uses that profile.
2. If the first argument does not match a profile, it falls back to the defined `default_profile` and passes all arguments straight through to the `jira` CLI.
3. It merges the profile's environment variables (`JIRA_CONFIG_FILE`, `JIRA_API_TOKEN`, `JIRA_AUTH_TYPE`) and executes the `jira` binary with the forwarded command.

---

## Configuration

### 1. Profiles Config (`~/.jira-profiles.json`)
Stores the mapping of server profiles, configuration files, and authentication tokens:
```json
{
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
```

### 2. Predefined Queries Config (`~/.jira-queries.json`)
Stores shortcuts/aliases for long JQL queries or complex commands:
```json
{
  "work": {
    "My Work Open Issues": "issue list -q \"project = WORK AND resolution = Unresolved AND assignee = currentuser()\""
  },
  "global": {
    "All Open Bugs": "issue list -q \"issuetype = Bug AND status = Open\""
  }
}
```

---

## Usage

### 1. Show Help & Configured Profiles
```bash
python jira_wrapper.py --help
```

### 2. List Profiles
```bash
python jira_wrapper.py --list
```

### 3. Debug Profile Environment Variables
Verifies how paths and tokens resolve without executing the CLI:
```bash
python jira_wrapper.py --debug-env work
```

### 4. Execute Commands

*   **Explicit Profile Selection (Inline):**
    ```bash
    python jira_wrapper.py work issue list
    ```
*   **Default Profile Execution (Inline):**
    ```bash
    python jira_wrapper.py issue list
    ```
*   **Interactive Profile Selection (Menu) with Inline Command:**
    ```bash
    python jira_wrapper.py --menu issue list
    # or
    python jira_wrapper.py -m issue list
    ```
*   **Run Predefined Query by Name:**
    ```bash
    python jira_wrapper.py work -pq "My Work Open Issues"
    ```
*   **Run Predefined Query Selected from Menu:**
    ```bash
    python jira_wrapper.py work -pq
    ```
*   **Interactive Commenting on Issues:**
    ```bash
    python jira_wrapper.py work comment
    # or
    python jira_wrapper.py work -c
    ```
*   **Semi-interactive Commenting on a Specific Issue:**
    Prompts only for the comment body text:
    ```bash
    python jira_wrapper.py work comment KEY-123
    ```
*   **Fully Inline Commenting (No Prompts):**
    ```bash
    python jira_wrapper.py work comment KEY-123 "Here is a comment to post directly"
    ```
*   **Download XML for a Single Issue:**
    ```bash
    python jira_wrapper.py work xml KEY-123 [output_file.xml]
    ```
*   **Download XML for All Unresolved Issues:**
    Downloads the XML representation for every unresolved issue matching the profile's query:
    ```bash
    python jira_wrapper.py work xml-all
    # or
    python jira_wrapper.py work -xa
    ```
*   **Fully Interactive Mode (Select Profile & choose command, predefined query, comment, or XML download via menus):**
    ```bash
    python jira_wrapper.py
    ```

---

## Shell Aliases (Recommended)

To run the wrapper as a drop-in replacement for the `jira` command, set up an alias in your shell:

### Bash / Zsh
Add this to your `~/.bashrc` or `~/.zshrc`:
```bash
alias jiras="python D:/2_ADAS_TOOLS/jira_cli_wrapper/jira_wrapper.py"
```

### Windows (PowerShell)
Add this to your PowerShell `$PROFILE`:
```powershell
function jiras { & python D:\2_ADAS_TOOLS\jira_cli_wrapper\jira_wrapper.py $args }
```
Now, you can simply run commands like:
```powershell
jiras work issue list
jiras issue list
```
