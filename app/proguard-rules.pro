# Keep the JavaScript bridge intact if minification is ever enabled.
-keepattributes JavascriptInterface
-keepclassmembers class com.hosungna.irataxcalc.MainActivity$JsBridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keep class com.google.android.gms.ads.** { *; }
