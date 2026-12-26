# Tool locations. Override any of these in the environment. Defaults are the macOS (Homebrew) paths used
# for the original build.
export E2FS=${E2FS:-/opt/homebrew/opt/e2fsprogs/sbin}
export BUILD_TOOLS=${BUILD_TOOLS:-/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0}
export APKTOOL_JAR=${APKTOOL_JAR:-/opt/homebrew/Cellar/apktool/3.0.3/libexec/apktool_3.0.3.jar}
# Java 8 or newer. (On the build Mac, Homebrew's JDK 17-25 crashed on start; Oracle's Java 8 worked.)
export JAVA=${JAVA:-java}
export IMAGE=${IMAGE:-nos-port}
