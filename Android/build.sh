set -eu
mkdir -p classes
javac -source 8 -target 8 -bootclasspath android.jar -d classes Home.java
java -cp dx.jar com.android.dx.command.Main --dex --min-sdk-version=24 --output=classes.dex classes
./aapt2 link -I android.jar --manifest AndroidManifest.xml -A assets -o unsigned.apk
zip -q -0 unsigned.apk classes.dex
