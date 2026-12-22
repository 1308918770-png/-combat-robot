package cn.wb.arena;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * 格斗机器人装配台 / 训练场：整页就是一个本地 HTML（装配台 + 车库 + 训练场都在里面），
 * 这里只负责给它一个全屏横屏的 WebView，并把返回键交给页面（先回首页，首页再按才退出）。
 * 不放任何游戏逻辑在这里：页面本身就是电脑/手机浏览器能直接打开的那一份，改一处两边同步。
 */
public class MainActivity extends Activity {

    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);            // 车库存在 localStorage，必须开
        /* Honor the page's <meta viewport width=device-width>: without this the WebView
           defaults to a ~980px desktop layout and scales it down to fit, so every
           max-width media query with the mobile rules never fires and the garage/arena
           buttons end up off-screen. */
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setAllowFileAccess(true);
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        web.setWebViewClient(new WebViewClient());
        web.setBackgroundColor(0xFFECEAE5);
        setContentView(web);
        goImmersive();

        web.loadUrl("file:///android_asset/index.html");
    }

    /** 全屏沉浸：隐藏状态栏和导航栏，滑动时临时出现但不改变布局（immersive sticky）。 */
    private void goImmersive() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
        goImmersive();
    }

    @Override
    protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) goImmersive();
    }

    /** 返回键：页面在训练场/车库时先回首页，已经在首页才真正退出。 */
    @Override
    public void onBackPressed() {
        web.evaluateJavascript(
                "(function(){try{if(typeof mode!=='undefined'&&mode!=='home'){goHome();return 'stay';}"
                        + "}catch(e){}return 'exit';})()",
                new ValueCallback<String>() {
                    @Override
                    public void onReceiveValue(String value) {
                        if (value == null || !value.contains("stay")) {
                            MainActivity.super.onBackPressed();
                        }
                    }
                });
    }
}
