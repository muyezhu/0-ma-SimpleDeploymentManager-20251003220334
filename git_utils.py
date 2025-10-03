import subprocess
import shlex

# Generic helper to run Git commands
def run_git_command(command_args, repo_path):
    """
    Runs a Git command in the specified repository path.
    Returns a tuple: (stdout, stderr, return_code)
    """
    try:
        process = subprocess.Popen(
            ['git'] + command_args,
            cwd=repo_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate()
        return stdout.strip(), stderr.strip(), process.returncode
    except FileNotFoundError:
        return "", "Git command not found. Ensure Git is installed and in PATH.", -1
    except Exception as e:
        return "", f"An unexpected error occurred: {str(e)}", -2

def fetch(repo_path):
    """Runs git fetch --all in the repository."""
    return run_git_command(['fetch', '--all', '--prune'], repo_path)

def get_branches(repo_path):
    """Lists all local and remote branches."""
    # Using --format='%(refname:short)' to get clean branch names
    stdout, stderr, retcode = run_git_command(['branch', '-a', "--format='%(refname:short)'"], repo_path)
    if retcode == 0:
        # Filter out empty lines or lines that are not branch names (e.g., HEAD pointer)
        branches = [line for line in stdout.split('\n') if line and not line.startswith('HEAD ->')]
        return branches, stderr, retcode
    return stdout, stderr, retcode


def get_tags(repo_path):
    """Lists all tags."""
    return run_git_command(['tag', '-l'], repo_path)

def get_log(repo_path, count=20):
    """Gets the commit log (e.g., git log --oneline -n count)."""
    return run_git_command(['log', '--oneline', '--decorate', f'-n{count}'], repo_path)

def checkout(repo_path, ref_name):
    """
    Performs git checkout <ref_name>.
    If ref_name is a remote branch, it creates and checks out a local branch that tracks it.
    """
    # First, get a list of remote branches without the 'remotes/' prefix.
    remotes_stdout, _, _ = run_git_command(['for-each-ref', '--format=%(refname:short)', 'refs/remotes'], repo_path)
    remote_branches = remotes_stdout.split('\n')

    if ref_name in remote_branches:
        # This is a remote branch, e.g., 'origin/feature-x'.
        # We want to create a local branch 'feature-x' that tracks it.
        # 'git checkout <branch>' does this automatically if <branch> doesn't
        # exist locally but 'origin/<branch>' (or other remote) does.
        
        # Extract local branch name. e.g., 'origin/feature/foo' -> 'feature/foo'
        parts = ref_name.split('/')
        if len(parts) > 1:
            local_branch_name = '/'.join(parts[1:])
            safe_local_branch_name = shlex.quote(local_branch_name)
            # Perform checkout on the local branch name
            return run_git_command(['checkout', local_branch_name], repo_path)

    # If it's not a remote branch (or logic above fails), fall back to direct checkout.
    # This handles local branches, tags, and commit hashes.
    safe_ref_name = shlex.quote(ref_name)
    return run_git_command(['checkout', safe_ref_name], repo_path)

def pull(repo_path):
    """Performs git pull on the current branch."""
    return run_git_command(['pull'], repo_path)

def get_current_branch_or_commit(repo_path):
    """Gets the current active branch or commit hash if detached HEAD."""
    # Try to get branch name
    stdout, stderr, retcode = run_git_command(['rev-parse', '--abbrev-ref', 'HEAD'], repo_path)
    if retcode == 0 and stdout != 'HEAD':
        return stdout, stderr, retcode
    
    # If HEAD, likely detached, get commit hash
    return run_git_command(['rev-parse', 'HEAD'], repo_path)
