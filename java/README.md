# Java

`brew/devtools.txt` offers two JDKs. `openjdk` is the latest release, and
`openjdk@25` is the current long-term support release. Homebrew keeps both out
of the way, so macOS doesn't find either one by itself.

`java/install.py` links each JDK that Homebrew has installed into
`~/Library/Java/JavaVirtualMachines`. Run it again after installing another one.
macOS looks there for the whole desktop, so these all find the JDKs without any
shell configuration:

- `/usr/bin/java`, `/usr/bin/javac` and the other Java commands of macOS
- `/usr/libexec/java_home`, which prints the path of a JDK
- Gradle toolchains
- IntelliJ IDEA

The links go through Homebrew's `opt` directory, so `brew upgrade` doesn't break
them. Homebrew's own instructions put the links in `/Library/Java`, which works
the same way but needs `sudo`.

```
# Link the JDKs
mkdir -p ~/Library/Java/JavaVirtualMachines
ln -s "$(brew --prefix)/opt/openjdk/libexec/openjdk.jdk" \
    ~/Library/Java/JavaVirtualMachines/openjdk.jdk
ln -s "$(brew --prefix)/opt/openjdk@25/libexec/openjdk.jdk" \
    ~/Library/Java/JavaVirtualMachines/openjdk-25.jdk

# List what macOS found. The first one is the default.
/usr/libexec/java_home -V
```

## Pinning a project

The newest JDK is the default. To use another one in a project, put its version
in a `.java-version` file at the top of the project:

```
echo 25 > .java-version
cd .
java -version
```

`zsh/java-functions.sh` sets `JAVA_HOME` to that JDK in the project's
directories, and unsets it elsewhere. It runs when a shell starts and when you
change directory, which is what the `cd .` above is for. The prompt can show the
old version for up to an hour, because it caches it for each directory. The Java
commands of macOS, Gradle and Maven all follow `JAVA_HOME`.

This is the same file that jenv reads, but jenv added about a second to the
start of every shell. Here a shell only looks for the file, and runs `java_home`
when it finds one.

Apps don't read the shell's `JAVA_HOME`. A Gradle toolchain in the build pins the
version for those too, and IntelliJ IDEA has a setting for each project.
