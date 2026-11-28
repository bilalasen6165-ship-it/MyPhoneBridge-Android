#!/bin/sh 
set -e 
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" 
CLASSPATH="$DIR/gradle/wrapper/gradle-wrapper.jar" 
exec java -Xmx1024m -Xms256m -classpath "$CLASSPATH" org.gradle.wrapper.GradleWrapperMain "$@" 
