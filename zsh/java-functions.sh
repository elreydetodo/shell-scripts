# Keeps JAVA_HOME on the JDK that the current project needs. This is zsh, and
# works only on macOS. java/README.md describes it.

[[ -x /usr/libexec/java_home ]] || return 0

# Sets JAVA_HOME to the JDK whose version is in the nearest .java-version file,
# in this directory or one above it. Where there is no such file, it unsets the
# JAVA_HOME that it set before, and leaves any other value alone.
set_project_java_home() {
    local directory=$PWD version jdk
    # Stops at the top. In a directory that was deleted, $PWD can be just ".".
    while [[ "$directory" == /?* && ! -r "$directory/.java-version" ]]; do
        directory=${directory:h}
    done
    if [[ -r "$directory/.java-version" ]]; then
        read -r version <"$directory/.java-version"
        if jdk=$(/usr/libexec/java_home -F -v "$version" 2>/dev/null); then
            # The second variable is exported so that a nested shell also knows
            # where the value came from.
            export JAVA_HOME=$jdk PROJECT_JAVA_HOME=$jdk
            return
        fi
        print -u2 "There is no JDK $version, which $directory/.java-version asks for."
    fi
    if [[ -n "$PROJECT_JAVA_HOME" ]]; then
        [[ "$JAVA_HOME" == "$PROJECT_JAVA_HOME" ]] && unset JAVA_HOME
        unset PROJECT_JAVA_HOME
    fi
}

autoload -Uz add-zsh-hook
add-zsh-hook chpwd set_project_java_home
set_project_java_home
