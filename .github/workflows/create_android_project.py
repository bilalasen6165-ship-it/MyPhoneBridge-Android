import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FILES = {
    "settings.gradle": """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "MyPhoneBridgeAndroid"
include(":app")
""",

    "build.gradle": """plugins {
    id "com.android.application" version "8.5.2" apply false
}
""",

    "app/build.gradle": """plugins {
    id "com.android.application"
}

android {
    namespace "com.bilal.myphonebridge"
    compileSdk 34

    defaultConfig {
        applicationId "com.bilal.myphonebridge"
        minSdk 21
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }

    buildTypes {
        release {
            minifyEnabled false
            proguardFiles getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro"
        }
    }

    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}

dependencies {
    implementation "androidx.appcompat:appcompat:1.7.0"
    implementation "com.google.android.material:material:1.12.0"
}
""",

    "app/proguard-rules.pro": """# Add project specific ProGuard rules here.
""",

    "gradle/wrapper/gradle-wrapper.properties": """distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-8.7-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
""",

    "gradlew": """#!/bin/sh
set -e
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
APP_BASE_NAME="gradlew"
APP_HOME="$DIR"
CLASSPATH="$APP_HOME/gradle/wrapper/gradle-wrapper.jar"

DEFAULT_JVM_OPTS='"-Xmx1024m" "-Xms256m"'

if [ -n "$JAVA_HOME" ]; then
    JAVACMD="$JAVA_HOME/bin/java"
else
    JAVACMD="java"
fi

exec "$JAVACMD" $DEFAULT_JVM_OPTS -classpath "$CLASSPATH" org.gradle.wrapper.GradleWrapperMain "$@"
""",

    "gradlew.bat": """@rem Gradle startup script for Windows
@if "%DEBUG%"=="" @echo off
setlocal
set DIR=%~dp0
set GRADLE_USER_HOME=%USERPROFILE%\\.gradle
set JAVA_EXE=java.exe
if defined JAVA_HOME set "JAVA_EXE=%JAVA_HOME%\\bin\\java.exe"
set CLASSPATH=%DIR%gradle\\wrapper\\gradle-wrapper.jar
"%JAVA_EXE%" -Xmx1024m -Xms256m -classpath "%CLASSPATH%" org.gradle.wrapper.GradleWrapperMain %*
endlocal
""",

    "app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />

    <application
        android:allowBackup="true"
        android:label="MyPhoneBridge"
        android:supportsRtl="true"
        android:theme="@style/Theme.Material3.DayNight.NoActionBar"
        android:usesCleartextTraffic="true">

        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>

</manifest>
""",

    "app/src/main/res/layout/activity_main.xml": """<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:padding="20dp">

    <TextView
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:text="MyPhoneBridge LAN Client"
        android:textSize="22sp"
        android:textStyle="bold"
        android:layout_marginBottom="16dp" />

    <EditText
        android:id="@+id/etIp"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:hint="Desktop IP (e.g. 192.168.1.10)"
        android:inputType="text"
        android:layout_marginBottom="12dp" />

    <EditText
        android:id="@+id/etPort"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:hint="Port (e.g. 5000)"
        android:inputType="number"
        android:text="5000"
        android:layout_marginBottom="16dp" />

    <Button
        android:id="@+id/btnConnect"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:text="Connect" />

    <TextView
        android:id="@+id/tvStatus"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:text="Status: Ready"
        android:textSize="16sp"
        android:layout_marginTop="20dp" />

</LinearLayout>
""",

    "app/src/main/java/com/bilal/myphonebridge/MainActivity.java": """package com.bilal.myphonebridge;

import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

public class MainActivity extends AppCompatActivity {

    private EditText etIp;
    private EditText etPort;
    private Button btnConnect;
    private TextView tvStatus;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        etIp = findViewById(R.id.etIp);
        etPort = findViewById(R.id.etPort);
        btnConnect = findViewById(R.id.btnConnect);
        tvStatus = findViewById(R.id.tvStatus);

        btnConnect.setOnClickListener(v -> {
            String ip = etIp.getText().toString().trim();
            String portStr = etPort.getText().toString().trim();

            if (ip.isEmpty() || portStr.isEmpty()) {
                tvStatus.setText("Status: Enter both IP and Port");
                return;
            }

            int port;
            try {
                port = Integer.parseInt(portStr);
            } catch (NumberFormatException e) {
                tvStatus.setText("Status: Invalid port number");
                return;
            }

            tvStatus.setText("Status: Connecting to " + ip + ":" + port + "...");
            btnConnect.setEnabled(false);

            new Thread(() -> {
                Socket socket = new Socket();
                try {
                    socket.connect(new InetSocketAddress(ip, port), 5000);
                    OutputStream out = socket.getOutputStream();
                    out.write("HELLO_FROM_ANDROID\\n".getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    socket.close();

                    runOnUiThread(() -> {
                        tvStatus.setText("Status: Connected to " + ip + ":" + port);
                        btnConnect.setEnabled(true);
                    });
                } catch (Exception e) {
                    String err = e.getMessage() != null ? e.getMessage() : e.getClass().getSimpleName();
                    runOnUiThread(() -> {
                        tvStatus.setText("Status: Failed - " + err);
                        btnConnect.setEnabled(true);
                    });
                }
            }).start();
        });
    }
}
"""
}

WRAPPER_JAR_URL = "https://raw.githubusercontent.com/gradle/gradle/v8.7.0/gradle/wrapper/gradle-wrapper.jar"

def main():
    for rel_path, content in FILES.items():
        full_path = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print("Created:", rel_path)

    jar_path = os.path.join(BASE_DIR, "gradle", "wrapper", "gradle-wrapper.jar")
    try:
        print("Downloading gradle-wrapper.jar...")
        urllib.request.urlretrieve(WRAPPER_JAR_URL, jar_path)
        print("Downloaded:", "gradle/wrapper/gradle-wrapper.jar")
    except Exception as e:
        print("Warning: Could not download gradle-wrapper.jar automatically:", e)
        print("You can place gradle-wrapper.jar into gradle/wrapper/ manually.")

if __name__ == "__main__":
    main()