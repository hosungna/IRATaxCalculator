package com.hosungna.irataxcalc

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.res.Configuration
import android.os.Bundle
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.Toast
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import com.google.android.gms.ads.AdListener
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.AdSize
import com.google.android.gms.ads.AdView
import com.google.android.gms.ads.LoadAdError
import com.google.android.gms.ads.MobileAds

/**
 * IRA Tax Benefit Calculator — native shell around the bundled offline calculator
 * (app/src/main/assets/index.html) with a pinned AdMob banner and native
 * Share / Copy / haptic bridge.
 */
class MainActivity : Activity() {

    companion object {
        /** AdMob (hosungna.cpa@gmail.com / pub-2947983745736162) — Android app "IRA Tax Benefit Calculator". */
        private const val BANNER_UNIT_ID = "ca-app-pub-2947983745736162/6478528720"
        private const val PAGE_URL = "file:///android_asset/index.html"
    }

    private lateinit var webView: WebView
    private lateinit var adContainer: FrameLayout
    private var adView: AdView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val chrome = ContextCompat.getColor(this, R.color.chrome_bg)
        val pageBg = ContextCompat.getColor(this, R.color.page_bg)

        // Edge-to-edge (enforced for targetSdk 35+): we pad for the system bars ourselves.
        WindowCompat.setDecorFitsSystemWindows(window, false)
        val insetsController = WindowCompat.getInsetsController(window, window.decorView)
        insetsController.isAppearanceLightStatusBars = false
        insetsController.isAppearanceLightNavigationBars = false

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(chrome)
        }

        webView = WebView(this).apply {
            setBackgroundColor(pageBg)
        }
        root.addView(webView, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))

        adContainer = FrameLayout(this).apply {
            setBackgroundColor(pageBg)
        }
        root.addView(
            adContainer,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        )

        setContentView(root)

        ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or
                    WindowInsetsCompat.Type.displayCutout() or
                    WindowInsetsCompat.Type.ime()
            )
            v.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            insets
        }

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = true
            allowContentAccess = true
            mediaPlaybackRequiresUserGesture = true
        }
        webView.addJavascriptInterface(JsBridge(), "AndroidBridge")
        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val url = request?.url?.toString() ?: return false
                if (url.startsWith("file://")) return false
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, request.url))
                } catch (_: Exception) {
                }
                return true
            }
        }
        webView.loadUrl(PAGE_URL)

        MobileAds.initialize(this)
        loadBanner()
    }

    private fun isNightMode(): Boolean =
        (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES

    private fun loadBanner() {
        val ad = AdView(this)
        ad.adUnitId = BANNER_UNIT_ID
        ad.setAdSize(AdSize.BANNER)
        ad.visibility = View.GONE
        ad.adListener = object : AdListener() {
            override fun onAdLoaded() {
                ad.visibility = View.VISIBLE
            }

            override fun onAdFailedToLoad(error: LoadAdError) {
                ad.visibility = View.GONE
            }
        }
        adContainer.addView(
            ad,
            FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER_HORIZONTAL
            )
        )
        adView = ad
        ad.loadAd(AdRequest.Builder().build())
    }

    /** Methods exposed to the bundled page as window.AndroidBridge. */
    inner class JsBridge {
        @JavascriptInterface
        fun share(text: String) {
            runOnUiThread {
                try {
                    val intent = Intent(Intent.ACTION_SEND).apply {
                        type = "text/plain"
                        putExtra(Intent.EXTRA_SUBJECT, "IRA tax benefit estimate")
                        putExtra(Intent.EXTRA_TEXT, text)
                    }
                    startActivity(Intent.createChooser(intent, "Share summary"))
                } catch (_: Exception) {
                }
            }
        }

        @JavascriptInterface
        fun copy(text: String) {
            runOnUiThread {
                try {
                    val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    cm.setPrimaryClip(ClipData.newPlainText("IRA tax benefit summary", text))
                    if (::webView.isInitialized) {
                        webView.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
                    }
                    Toast.makeText(this@MainActivity, "Summary copied", Toast.LENGTH_SHORT).show()
                } catch (_: Exception) {
                }
            }
        }

        @JavascriptInterface
        fun haptic() {
            runOnUiThread {
                if (::webView.isInitialized) {
                    webView.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
                }
            }
        }
    }

    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) {
            webView.goBack()
            return
        }
        super.onBackPressed()
    }

    override fun onDestroy() {
        adView?.destroy()
        if (::webView.isInitialized) {
            webView.destroy()
        }
        super.onDestroy()
    }
}
