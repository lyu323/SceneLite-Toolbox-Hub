package com.yuanbao.scenelite;

import android.app.Activity;
import android.app.ActivityManager;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.util.Base64;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.BroadcastReceiver;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.os.SystemClock;
import android.os.Vibrator;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.view.Window;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URL;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.io.InputStreamReader;
import java.io.FileOutputStream;
import java.lang.reflect.Method;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TimeZone;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import android.app.AppOpsManager;
import android.app.usage.UsageStats;
import android.app.usage.UsageStatsManager;
import android.content.pm.PermissionInfo;
import android.content.pm.Signature;
import android.content.res.Configuration;
import android.media.MediaScannerConnection;
import android.net.ConnectivityManager;
import android.net.DhcpInfo;
import android.net.NetworkInfo;
import android.net.TrafficStats;
import android.net.wifi.WifiInfo;
import android.net.wifi.WifiManager;
import android.os.BatteryManager;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.view.Display;

import org.json.JSONObject;
import org.json.JSONArray;

import rikka.shizuku.Shizuku;

public class MainActivity extends Activity {

    private static final int REQ_SHIZUKU = 1001;

    // v12：Root 与执行引擎
    private static final String PREF_RUNTIME = "tb_runtime";
    private volatile boolean rootGranted = false;
    private volatile String rootUid = "";
    private volatile String rootBinary = "";
    private volatile String rootManager = "";
    private volatile boolean rootEnabled = true;
    private volatile int execMode = 0; // 0 自动 / 1 Shizuku / 2 Root / 3 普通
    private volatile boolean rootProbeDone = false;

    private static final String SHIZUKU_PERM = "moe.shizuku.manager.permission.API_V23";
    private static final String SHIZUKU_PKG = "moe.shizuku.privileged.api";
    private static final String PREFS = "toolbox_prefs";
    private static final String KEY_PRIV = "priv_enabled";
    private static final int MAX_OUT = 120000;

    private WebView web;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        try {
            getWindow().getClass().getMethod("setStatusBarColor", int.class)
                    .invoke(getWindow(), 0xFF0D1526);
        } catch (Throwable ignored) {
        }

        try {
            execMode = getSharedPreferences(PREF_RUNTIME, MODE_PRIVATE)
                    .getInt("exec_mode", 0);
        } catch (Throwable ignored) {}
        web = new WebView(this);
        web.postDelayed(new Runnable() {
            public void run() { probeRootAsync(); }
        }, 1800);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(true);
        web.getSettings().setUseWideViewPort(true);
        web.addJavascriptInterface(new Bridge(), "TB");
        try {
            Shizuku.addRequestPermissionResultListener(
                    new Shizuku.OnRequestPermissionResultListener() {
                        public void onRequestPermissionResult(int requestCode, int grantResult) {
                            boolean ok = grantResult == PackageManager.PERMISSION_GRANTED;
                            if (ok && Build.VERSION.SDK_INT >= 23) {
                                try {
                                    if (checkSelfPermission(SHIZUKU_PERM)
                                            != PackageManager.PERMISSION_GRANTED) {
                                        MainActivity.this.requestPermissions(
                                                new String[]{SHIZUKU_PERM}, REQ_SHIZUKU);
                                    }
                                } catch (Throwable ignored) {
                                }
                            }
                            pushState();
                            js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
                            js("window.__onShizukuResult&&window.__onShizukuResult(" + ok + ")");
                            toast(ok ? "Shizuku 授权成功" : "Shizuku 授权被拒绝");
                        }
                    });
        } catch (Throwable ignored) {
        }
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                pushState();
            }
        });
        setContentView(web);
        String route = getIntent() != null ? getIntent().getStringExtra("tb_route") : null;
        web.loadUrl("file:///android_asset/index.html"
                + (route != null && route.length() > 0 ? "#" + route : ""));
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String route = intent != null ? intent.getStringExtra("tb_route") : null;
        if (route != null && route.length() > 0 && web != null) {
            js("location.hash=" + q(route));
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        pushState();
        js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        super.onRequestPermissionsResult(code, perms, results);
        pushState();
        js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
            return;
        }
        super.onBackPressed();
    }

    // ---------- JS 通道 ----------

    private void js(final String script) {
        if (web == null) {
            return;
        }
        web.post(new Runnable() {
            public void run() {
                try {
                    web.evaluateJavascript(script, null);
                } catch (Throwable ignored) {
                }
            }
        });
    }

    private void pushState() {
        js("window.__onState&&window.__onState(" + stateJson() + ")");
    }

    private void toast(final String text) {
        runOnUiThread(new Runnable() {
            public void run() {
                try {
                    Toast.makeText(MainActivity.this, text, Toast.LENGTH_SHORT).show();
                } catch (Throwable ignored) {
                }
            }
        });
    }

    // ---------- Bridge ----------

    /** v1.6：固定线程池执行 shell 命令，避免每轮采集反复创建线程。 */
    private final ExecutorService shellPool = Executors.newFixedThreadPool(4);

    private class Bridge {

        /** 控制台 App 改端口后会广播过来，返回它当前使用的端口（0 表示未收到）。 */
        @JavascriptInterface
        public int consolePort() {
            return getSharedPreferences("tb_runtime", MODE_PRIVATE)
                    .getInt("console_port", 0);
        }

        @JavascriptInterface
        public String rootState() {
            return rootScanJson().toString();
        }

        @JavascriptInterface
        public void requestRoot(String id) { MainActivity.this.requestRoot(id); }

        @JavascriptInterface
        public void rootProbe(String id) { MainActivity.this.rootProbe(id); }

        @JavascriptInterface
        public void envCheck(String id) { MainActivity.this.envCheck(id); }

        @JavascriptInterface
        public void setRootEnabled(boolean on) {
            rootEnabled = on;
            pushState();
            toast(on ? "已启用 Root 执行" : "已停用 Root 执行，命令将回落到其它引擎");
        }

        @JavascriptInterface
        public void setExecMode(int m) {
            if (m < 0 || m > 3) m = 0;
            execMode = m;
            getSharedPreferences(PREF_RUNTIME, MODE_PRIVATE).edit().putInt("exec_mode", m).apply();
            pushState();
            String[] n = {"自动", "Shizuku", "Root", "普通"};
            toast("执行引擎已切换为：" + n[m]);
        }

        @JavascriptInterface
        public int execMode() { return execMode; }

        /** 以指定引擎执行命令，mode 为空表示跟随当前选择。 */
        @JavascriptInterface
        public void execAs(final String cmd, final String mode, final String id) {
            shellPool.execute(new Runnable() {
                public void run() {
                    String fm = (mode == null || mode.length() == 0 || mode.equals("auto"))
                            ? null : mode;
                    Result r;
                    try {
                        r = runShell(cmd, fm);
                    } catch (Throwable t2) {
                        r = new Result();
                        r.ok = false;
                        r.err = "执行异常：" + t2;
                        r.code = -1;
                        r.mode = fm == null ? pickMode() : fm;
                    }
                    final String payload = "{\"ok\":" + r.ok + ",\"mode\":" + q(r.mode)
                            + ",\"cmd\":" + q(cmd) + ",\"out\":" + q(r.out)
                            + ",\"err\":" + q(r.err) + ",\"code\":" + r.code + "}";
                    final String fid = id;
                    js("window.__onExec&&window.__onExec(" + q(fid) + "," + payload + ")");
                }
            });
        }

        @JavascriptInterface
        public String state() {
            return stateJson();
        }

        @JavascriptInterface
        public String apps() {
            return appsJson();
        }

        @JavascriptInterface
        public void loadApps() {
            js("window.__onApps&&window.__onApps(" + appsJson() + ")");
        }

        @JavascriptInterface
        public String sensors() {
            return sensorsJson();
        }

        @JavascriptInterface
        public String appDetail(String pkg) {
            return appDetailJson(pkg);
        }

        @JavascriptInterface
        public void exec(final String cmd, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    Result r = runShell(cmd);
                    String payload = "{\"ok\":" + r.ok + ",\"mode\":" + q(r.mode)
                            + ",\"cmd\":" + q(cmd) + ",\"out\":" + q(r.out)
                            + ",\"err\":" + q(r.err) + ",\"code\":" + r.code + "}";
                    js("window.__onExec&&window.__onExec(" + q(id) + "," + payload + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public void setPrivEnabled(boolean on) {
            MainActivity.this.setPrivEnabled(on);
            pushState();
            toast(on ? "已重新启用 Shizuku 特权" : "已停用特权，命令将以普通权限运行");
        }

        @JavascriptInterface
        public void openShizukuManager() {
            Intent i = getPackageManager().getLaunchIntentForPackage(SHIZUKU_PKG);
            if (i == null) {
                toast("未找到 Shizuku 应用");
                return;
            }
            try {
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
                toast("请在 Shizuku → 应用管理 中取消本应用授权");
            } catch (Throwable t) {
                toast("打开失败：" + t.getMessage());
            }
        }

        @JavascriptInterface
        public void revokeSystemPermission() {
            final String cmd = "pm revoke " + getPackageName() + " " + SHIZUKU_PERM;
            new Thread(new Runnable() {
                public void run() {
                    Result r = runShell(cmd);
                    String text = (r.out + "\n" + r.err).trim();
                    if (text.length() == 0) {
                        text = "命令已执行，未返回输出";
                    }
                    setPrivEnabled(false);
                    js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
                    js("window.__onRevoke&&window.__onRevoke(" + q(text) + "," + r.ok + ")");
                    web.postDelayed(new Runnable() {
                        public void run() {
                            pushState();
                        }
                    }, 400);
                }
            }).start();
        }

        @JavascriptInterface
        public void openLink(String url) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            } catch (Throwable ignored) {
            }
        }

        /** v1.1：页面可单独读取 Shizuku 状态（不依赖完整 state）。 */
        @JavascriptInterface
        public String shizukuState() {
            return shizukuJson();
        }

        /** v1.1：页面主动刷新一次授权状态。 */
        @JavascriptInterface
        public void shizukuRefresh() {
            pushState();
            js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
        }

        /** v1.1：用 Shizuku 引擎跑一条只读命令，验证授权是否真正可用。 */
        @JavascriptInterface
        public void shizukuTest(final String id) {
            final String cmd = "id; echo 'SHIZUKU_TEST_OK'; getprop ro.build.version.release";
            new Thread(new Runnable() {
                public void run() {
                    Result r = runShell(cmd, "shizuku");
                    String payload = "{\"ok\":" + r.ok + ",\"mode\":" + q(r.mode)
                            + ",\"out\":" + q(r.out) + ",\"err\":" + q(r.err) + "}";
                    js("window.__onShizukuTest&&window.__onShizukuTest(" + q(id) + "," + payload + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public void requestShizuku() {
            MainActivity.this.setPrivEnabled(true);
            if (shizukuGranted()) {
                toast("Shizuku 已授权");
                pushState();
                js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
                return;
            }
            if (!shizukuInstalled()) {
                toast("未检测到 Shizuku，请先安装");
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW,
                            Uri.parse("https://shizuku.rikka.app/")));
                } catch (Throwable ignored) {
                }
                return;
            }
            if (!shizukuRunning()) {
                toast("Shizuku 服务未启动，请先在 Shizuku 中启动");
                Intent i = getPackageManager().getLaunchIntentForPackage(SHIZUKU_PKG);
                if (i != null) {
                    try {
                        startActivity(i);
                    } catch (Throwable ignored) {
                    }
                }
                return;
            }
            // v1.2：优先调用 Shizuku.requestPermission，让 Shizuku 管理器弹出
            // 「要允许 XXX 使用 Shizuku 吗？ / 始终允许 / 拒绝」原生授权对话框。
            // 系统运行时权限由 Shizuku 管理器在用户点「始终允许」后自动授予，
            // 因此不能先用 requestPermissions 抢弹系统框，否则永远走不到这里。
            boolean requested = false;
            try {
                Shizuku.requestPermission(REQ_SHIZUKU);
                requested = true;
            } catch (Throwable ignored) {
            }
            if (!requested) {
                // 老版本 Shizuku / Sui 没有 requestPermission 时，回落到系统权限申请
                try {
                    if (Build.VERSION.SDK_INT >= 23) {
                        MainActivity.this.requestPermissions(
                                new String[]{SHIZUKU_PERM}, REQ_SHIZUKU);
                        requested = true;
                    }
                } catch (Throwable ignored) {
                }
            }
            toast(requested ? "已弹出授权请求，请选择「始终允许」" : "无法发起授权，请打开 Shizuku 管理器");
            js("window.__onShizukuPrompt&&window.__onShizukuPrompt(" + requested + ")");
            web.postDelayed(new Runnable() {
                public void run() {
                    pushState();
                    js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
                }
            }, 1200);
            web.postDelayed(new Runnable() {
                public void run() {
                    pushState();
                    js("window.__onShizukuAuth&&window.__onShizukuAuth(" + shizukuJson() + ")");
                }
            }, 3500);
        }

        /** v1.2：单独补齐系统运行时权限（Shizuku 弹窗被拒绝或 pm revoke 后用）。 */
        @JavascriptInterface
        public void requestShizukuSystem() {
            try {
                if (Build.VERSION.SDK_INT >= 23
                        && checkSelfPermission(SHIZUKU_PERM) != PackageManager.PERMISSION_GRANTED) {
                    MainActivity.this.requestPermissions(
                            new String[]{SHIZUKU_PERM}, REQ_SHIZUKU);
                    toast("已发起系统权限申请");
                } else {
                    toast("系统权限已授予，无需补齐");
                }
            } catch (Throwable t) {
                toast("申请失败：" + t.getMessage());
            }
        }

        /** v1.2：状态栏跟随主题。 */
        @JavascriptInterface
        public void setThemeColor(final String color) {
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        int c = android.graphics.Color.parseColor(color);
                        getWindow().getClass().getMethod("setStatusBarColor", int.class)
                                .invoke(getWindow(), c);
                    } catch (Throwable ignored) {
                    }
                }
            });
        }

        @JavascriptInterface
        public void openApp(String pkg) {
            Intent i = getPackageManager().getLaunchIntentForPackage(pkg);
            if (i == null) {
                toast("该应用没有可启动的界面");
                return;
            }
            try {
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Throwable t) {
                toast("启动失败：" + t.getMessage());
            }
        }

        @JavascriptInterface
        public void appSettings(String pkg) {
            try {
                Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + pkg));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Throwable t) {
                toast("打开失败：" + t.getMessage());
            }
        }

        @JavascriptInterface
        public void uninstall(String pkg) {
            try {
                Intent i = new Intent(Intent.ACTION_DELETE, Uri.parse("package:" + pkg));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Throwable t) {
                toast("无法发起卸载：" + t.getMessage());
            }
        }

        @JavascriptInterface
        public void copy(String text) {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                cm.setPrimaryClip(ClipData.newPlainText("toolbox", text));
                toast("已复制");
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void share(String text) {
            try {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("text/plain");
                i.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(i, "分享"));
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void toast(String text) {
            MainActivity.this.toast(text);
        }

        @JavascriptInterface
        public void vibrate() {
            try {
                Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v != null) {
                    v.vibrate(30);
                }
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void refresh() {
            pushState();
            loadApps();
        }

        /** 创建桌面快捷方式：API 26+ 用 ShortcutManager，低版本用安装广播兜底。 */
        @JavascriptInterface
        public boolean pinShortcut(String id, String label, String route) {
            Intent launch = new Intent(MainActivity.this, MainActivity.class);
            launch.setAction(Intent.ACTION_VIEW);
            launch.putExtra("tb_route", route);
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            int resId = getResources().getIdentifier("ic_launcher", "drawable", getPackageName());
            if (Build.VERSION.SDK_INT >= 26) {
                try {
                    android.content.pm.ShortcutManager sm = (android.content.pm.ShortcutManager)
                            getSystemService(Context.SHORTCUT_SERVICE);
                    if (sm == null) {
                        return false;
                    }
                    android.content.pm.ShortcutInfo.Builder b =
                            new android.content.pm.ShortcutInfo.Builder(MainActivity.this, id)
                                    .setShortLabel(label).setLongLabel(label).setIntent(launch);
                    if (resId != 0) {
                        b.setIcon(android.graphics.drawable.Icon.createWithResource(
                                MainActivity.this, resId));
                    }
                    sm.requestPinShortcut(b.build(), null);
                    toast("已请求把「" + label + "」添加到桌面");
                    return true;
                } catch (Throwable t) {
                    toast("创建失败：" + t.getMessage());
                    return false;
                }
            }
            try {
                Intent i = new Intent("com.android.launcher.action.INSTALL_SHORTCUT");
                i.putExtra(Intent.EXTRA_SHORTCUT_NAME, label);
                i.putExtra(Intent.EXTRA_SHORTCUT_INTENT, launch);
                if (resId != 0) {
                    i.putExtra(Intent.EXTRA_SHORTCUT_ICON_RESOURCE,
                            Intent.ShortcutIconResource.fromContext(MainActivity.this, resId));
                }
                sendBroadcast(i);
                toast("已发送桌面快捷方式请求（取决于启动器支持）");
                return true;
            } catch (Throwable t) {
                toast("创建失败：" + t.getMessage());
                return false;
            }
        }

        @JavascriptInterface
        public void openSysSettings(String action) {
            try {
                startActivity(new Intent(action).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            } catch (Throwable t) {
                try {
                    startActivity(new Intent(Settings.ACTION_SETTINGS)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    toast("该设置页不可用，已打开系统设置");
                } catch (Throwable ignored) {
                }
            }
        }

        @JavascriptInterface
        public void keepAwake(boolean on) {
            try {
                if (on) {
                    getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                } else {
                    getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
                toast(on ? "屏幕常亮已开启（仅本应用内生效）" : "屏幕常亮已关闭");
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void brightness(float value) {
            try {
                android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
                lp.screenBrightness = value < 0
                        ? android.view.WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE : value;
                getWindow().setAttributes(lp);
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void orientation(int mode) {
            try {
                int v = mode == 1 ? android.content.pm.ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
                        : mode == 2 ? android.content.pm.ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE
                        : android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED;
                setRequestedOrientation(v);
                toast(mode == 0 ? "已恢复自动旋转" : (mode == 1 ? "已锁定竖屏" : "已锁定横屏"));
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public String clipboard() {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                ClipData d = cm.getPrimaryClip();
                if (d != null && d.getItemCount() > 0) {
                    CharSequence c = d.getItemAt(0).getText();
                    if (c != null) {
                        return c.toString();
                    }
                }
            } catch (Throwable ignored) {
            }
            return "";
        }

        @JavascriptInterface
        public void quickNotice(String title, String text) {
            try {
                android.app.NotificationManager nm = (android.app.NotificationManager)
                        getSystemService(Context.NOTIFICATION_SERVICE);
                if (Build.VERSION.SDK_INT >= 26) {
                    nm.createNotificationChannel(new android.app.NotificationChannel(
                            "tb_quick", "工具箱快捷入口",
                            android.app.NotificationManager.IMPORTANCE_LOW));
                }
                Intent i = new Intent(MainActivity.this, MainActivity.class);
                i.putExtra("tb_route", "/terminal");
                int flags = Build.VERSION.SDK_INT >= 23
                        ? android.app.PendingIntent.FLAG_IMMUTABLE : 0;
                android.app.PendingIntent pi = android.app.PendingIntent.getActivity(
                        MainActivity.this, 1, i, flags);
                android.app.Notification.Builder nb = Build.VERSION.SDK_INT >= 26
                        ? new android.app.Notification.Builder(MainActivity.this, "tb_quick")
                        : new android.app.Notification.Builder(MainActivity.this);
                int resId = getResources().getIdentifier("ic_launcher", "drawable", getPackageName());
                nb.setSmallIcon(resId != 0 ? resId : android.R.drawable.ic_dialog_info)
                        .setContentTitle(title).setContentText(text)
                        .setContentIntent(pi).setOngoing(true).setAutoCancel(false);
                nm.notify(1001, nb.build());
                toast("已添加通知栏快捷入口");
            } catch (Throwable t) {
                toast("通知不可用，请检查通知权限");
            }
        }

        @JavascriptInterface
        public void clearNotice() {
            try {
                ((android.app.NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE))
                        .cancel(1001);
                toast("已移除通知入口");
            } catch (Throwable ignored) {
            }
        }

        // ---------- 新增：数据与文件能力 ----------

        @JavascriptInterface
        public void ensureStorage() {
            if (Build.VERSION.SDK_INT >= 23) {
                try {
                    if (MainActivity.this.checkSelfPermission(
                            android.Manifest.permission.WRITE_EXTERNAL_STORAGE)
                            != PackageManager.PERMISSION_GRANTED) {
                        MainActivity.this.requestPermissions(new String[]{
                                android.Manifest.permission.WRITE_EXTERNAL_STORAGE,
                                android.Manifest.permission.READ_EXTERNAL_STORAGE}, 2002);
                        toast("已申请存储权限，授权后重试即可");
                    }
                } catch (Throwable ignored) {
                }
            }
        }

        /** 自开机累计的网络流量与每应用排行。 */
        @JavascriptInterface
        public String traffic() {
            long totalRx = Math.max(0, TrafficStats.getTotalRxBytes());
            long totalTx = Math.max(0, TrafficStats.getTotalTxBytes());
            long mobileRx = Math.max(0, TrafficStats.getMobileRxBytes());
            long mobileTx = Math.max(0, TrafficStats.getMobileTxBytes());
            long wifiRx = Math.max(0, totalRx - mobileRx);
            long wifiTx = Math.max(0, totalTx - mobileTx);
            PackageManager pm = getPackageManager();
            List<Object[]> rows = new ArrayList<Object[]>();
            try {
                List<PackageInfo> list = pm.getInstalledPackages(0);
                for (int i = 0; i < list.size(); i++) {
                    PackageInfo pi = list.get(i);
                    if (pi.applicationInfo == null || pi.applicationInfo.uid < 10000) continue;
                    long rx = Math.max(0, TrafficStats.getUidRxBytes(pi.applicationInfo.uid));
                    long tx = Math.max(0, TrafficStats.getUidTxBytes(pi.applicationInfo.uid));
                    if (rx + tx < 1024) continue;
                    String name = pi.packageName;
                    try {
                        name = String.valueOf(pi.applicationInfo.loadLabel(pm));
                    } catch (Throwable ignored) {
                    }
                    rows.add(new Object[]{name, pi.packageName, rx, tx});
                }
            } catch (Throwable ignored) {
            }
            Collections.sort(rows, new Comparator<Object[]>() {
                public int compare(Object[] a, Object[] b) {
                    return Long.compare(((Long) b[2]) + ((Long) b[3]),
                            ((Long) a[2]) + ((Long) a[3]));
                }
            });
            StringBuilder b = new StringBuilder("{");
            b.append("\"totalRx\":").append(totalRx).append(",");
            b.append("\"totalTx\":").append(totalTx).append(",");
            b.append("\"mobileRx\":").append(mobileRx).append(",");
            b.append("\"mobileTx\":").append(mobileTx).append(",");
            b.append("\"wifiRx\":").append(wifiRx).append(",");
            b.append("\"wifiTx\":").append(wifiTx).append(",\"apps\":[");
            int n = Math.min(rows.size(), 30);
            for (int i = 0; i < n; i++) {
                Object[] r = rows.get(i);
                if (i > 0) b.append(",");
                b.append("{\"n\":").append(q((String) r[0]))
                        .append(",\"p\":").append(q((String) r[1]))
                        .append(",\"rx\":").append(r[2])
                        .append(",\"tx\":").append(r[3]).append("}");
            }
            b.append("],\"appTotal\":").append(rows.size()).append("}");
            return b.toString();
        }

        /** 危险权限反向索引：每个权限下有哪些应用申请。 */
        @JavascriptInterface
        public String permAudit() {
            PackageManager pm = getPackageManager();
            Map<String, Boolean> cache = new HashMap<String, Boolean>();
            Map<String, String> labels = new HashMap<String, String>();
            Map<String, List<String[]>> groups = new HashMap<String, List<String[]>>();
            try {
                List<PackageInfo> list = pm.getInstalledPackages(PackageManager.GET_PERMISSIONS);
                for (int i = 0; i < list.size(); i++) {
                    PackageInfo pi = list.get(i);
                    String appName = pi.packageName;
                    try {
                        if (pi.applicationInfo != null) {
                            appName = String.valueOf(pi.applicationInfo.loadLabel(pm));
                        }
                    } catch (Throwable ignored) {
                    }
                    String[] ps = pi.requestedPermissions;
                    if (ps == null) continue;
                    for (int j = 0; j < ps.length; j++) {
                        String perm = ps[j];
                        Boolean dg = cache.get(perm);
                        if (dg == null) {
                            String lab = perm;
                            try {
                                PermissionInfo pinfo = pm.getPermissionInfo(perm, 0);
                                dg = (pinfo.protectionLevel & PermissionInfo.PROTECTION_MASK_BASE)
                                        == PermissionInfo.PROTECTION_DANGEROUS;
                                try {
                                    lab = String.valueOf(pinfo.loadLabel(pm));
                                } catch (Throwable ignored) {
                                }
                            } catch (Throwable t) {
                                dg = Boolean.FALSE;
                            }
                            cache.put(perm, dg);
                            labels.put(perm, lab);
                        }
                        if (!dg.booleanValue()) continue;
                        List<String[]> g = groups.get(perm);
                        if (g == null) {
                            g = new ArrayList<String[]>();
                            groups.put(perm, g);
                        }
                        g.add(new String[]{appName, pi.packageName});
                    }
                }
            } catch (Throwable ignored) {
            }
            List<String> keys = new ArrayList<String>(groups.keySet());
            Collections.sort(keys, new Comparator<String>() {
                public int compare(String a, String c) {
                    return groups.get(c).size() - groups.get(a).size();
                }
            });
            StringBuilder b = new StringBuilder("{\"perms\":[");
            int n = Math.min(keys.size(), 45);
            for (int i = 0; i < n; i++) {
                String k = keys.get(i);
                List<String[]> g = groups.get(k);
                if (i > 0) b.append(",");
                b.append("{\"p\":").append(q(k))
                        .append(",\"n\":").append(q(labels.get(k) == null ? k : labels.get(k)))
                        .append(",\"c\":").append(g.size()).append(",\"apps\":[");
                int m = Math.min(g.size(), 24);
                for (int j = 0; j < m; j++) {
                    if (j > 0) b.append(",");
                    b.append("{\"n\":").append(q(g.get(j)[0]))
                            .append(",\"p\":").append(q(g.get(j)[1])).append("}");
                }
                b.append("]}");
            }
            b.append("],\"total\":").append(keys.size())
                    .append(",\"scanned\":").append(cache.size()).append("}");
            return b.toString();
        }

        /** 应用签名证书指纹与安装来源。 */
        @JavascriptInterface
        public String appSignature(String pkg) {
            try {
                PackageManager pm = getPackageManager();
                PackageInfo pi = pm.getPackageInfo(pkg, PackageManager.GET_SIGNATURES);
                StringBuilder b = new StringBuilder("{");
                b.append("\"ok\":true,");
                b.append("\"installer\":").append(q(pm.getInstallerPackageName(pkg))).append(",");
                b.append("\"version\":").append(q(pi.versionName == null ? "" : pi.versionName)).append(",");
                b.append("\"target\":").append(pi.applicationInfo == null ? 0 : pi.applicationInfo.targetSdkVersion).append(",");
                Signature[] sigs = pi.signatures;
                b.append("\"count\":").append(sigs == null ? 0 : sigs.length).append(",\"sigs\":[");
                if (sigs != null) {
                    for (int i = 0; i < sigs.length; i++) {
                        if (i > 0) b.append(",");
                        byte[] d = sigs[i].toByteArray();
                        b.append("{\"md5\":").append(q(fingerprint(d, "MD5")))
                                .append(",\"sha1\":").append(q(fingerprint(d, "SHA-1")))
                                .append(",\"sha256\":").append(q(fingerprint(d, "SHA-256")))
                                .append(",\"bytes\":").append(d.length).append("}");
                    }
                }
                b.append("]}");
                return b.toString();
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
        }

        /** 提取 APK 到公共 Download，失败回退到应用私有目录。 */
        @JavascriptInterface
        public void exportApk(final String pkg, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String payload;
                    try {
                        PackageManager pm = getPackageManager();
                        ApplicationInfo ai = pm.getApplicationInfo(pkg, 0);
                        File src = new File(ai.sourceDir);
                        if (!src.exists()) throw new IllegalStateException("APK 源文件不存在");
                        String ver = "";
                        try {
                            PackageInfo pi = pm.getPackageInfo(pkg, 0);
                            ver = pi.versionName == null ? "" : pi.versionName;
                        } catch (Throwable ignored) {
                        }
                        File dst = null;
                        boolean fallback = false;
                        try {
                            File dir = new File(Environment.getExternalStoragePublicDirectory(
                                    Environment.DIRECTORY_DOWNLOADS), "星野调度");
                            if (!dir.exists() && !dir.mkdirs()) {
                                throw new IllegalStateException("无法创建下载目录");
                            }
                            dst = new File(dir, pkg + "-" + ver + ".apk");
                            copyFile(src, dst);
                        } catch (Throwable e) {
                            fallback = true;
                            File dir = getExternalFilesDir("backup");
                            if (dir == null) dir = getFilesDir();
                            if (!dir.exists() && !dir.mkdirs()) {
                                throw new IllegalStateException("无法创建备用目录");
                            }
                            dst = new File(dir, pkg + "-" + ver + ".apk");
                            copyFile(src, dst);
                        }
                        try {
                            MediaScannerConnection.scanFile(MainActivity.this,
                                    new String[]{dst.getAbsolutePath()}, null, null);
                        } catch (Throwable ignored) {
                        }
                        payload = "{\"ok\":true,\"path\":" + q(dst.getAbsolutePath())
                                + ",\"size\":" + dst.length()
                                + ",\"fallback\":" + fallback + "}";
                    } catch (Throwable t) {
                        payload = "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
                    }
                    js("window.__onExport&&window.__onExport(" + q(id) + "," + payload + ")");
                }
            }).start();
        }

        /** 浏览外部存储目录。 */
        @JavascriptInterface
        public String listFiles(String path) {
            String root = Environment.getExternalStorageDirectory().getAbsolutePath();
            if (path == null || path.length() == 0) path = root;
            File dir = new File(path);
            if (!dir.getAbsolutePath().startsWith(root)) dir = new File(root);
            String cur = dir.getAbsolutePath();
            if (!dir.isDirectory()) {
                return "{\"ok\":false,\"root\":" + q(root) + ",\"path\":" + q(cur)
                        + ",\"err\":" + q("不是目录或没有访问权限") + "}";
            }
            File parent = dir.getParentFile();
            String par = (parent != null && parent.getAbsolutePath().startsWith(root))
                    ? parent.getAbsolutePath() : root;
            File[] fs = dir.listFiles();
            List<File> files = new ArrayList<File>();
            if (fs != null) {
                for (int i = 0; i < fs.length; i++) files.add(fs[i]);
            }
            Collections.sort(files, new Comparator<File>() {
                public int compare(File a, File c) {
                    if (a.isDirectory() != c.isDirectory()) return a.isDirectory() ? -1 : 1;
                    return a.getName().compareToIgnoreCase(c.getName());
                }
            });
            StringBuilder b = new StringBuilder("{");
            b.append("\"ok\":true,\"root\":").append(q(root))
                    .append(",\"path\":").append(q(cur))
                    .append(",\"parent\":").append(q(par))
                    .append(",\"truncated\":").append(files.size() > 300)
                    .append(",\"items\":[");
            int n = Math.min(files.size(), 300);
            for (int i = 0; i < n; i++) {
                File f = files.get(i);
                if (i > 0) b.append(",");
                b.append("{\"n\":").append(q(f.getName()))
                        .append(",\"p\":").append(q(f.getAbsolutePath()))
                        .append(",\"d\":").append(f.isDirectory() ? 1 : 0)
                        .append(",\"s\":").append(f.length())
                        .append(",\"t\":").append(f.lastModified()).append("}");
            }
            return b.append("],\"total\":").append(files.size()).append("}").toString();
        }

        /** 异步递归统计目录大小，避免卡住界面。 */
        @JavascriptInterface
        public void dirSize(final String path, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    long[] r = new long[]{0L, 0L};
                    try {
                        walkDir(new File(path), r, 0);
                    } catch (Throwable ignored) {
                    }
                    js("window.__onDirSize&&window.__onDirSize(" + q(id) + ","
                            + r[0] + "," + r[1] + ")");
                }
            }).start();
        }

        /** Wi-Fi / IP / DNS / 连接类型详情。 */
        @JavascriptInterface
        public String networkInfo() {
            StringBuilder b = new StringBuilder("{");
            b.append("\"locGranted\":").append(Build.VERSION.SDK_INT >= 23
                    && MainActivity.this.checkSelfPermission(
                    android.Manifest.permission.ACCESS_COARSE_LOCATION)
                    == PackageManager.PERMISSION_GRANTED).append(",");
            try {
                WifiManager wm = (WifiManager) getApplicationContext()
                        .getSystemService(Context.WIFI_SERVICE);
                WifiInfo wi = wm.getConnectionInfo();
                DhcpInfo dh = wm.getDhcpInfo();
                b.append("\"wifiEnabled\":").append(wm.isWifiEnabled()).append(",");
                if (wi != null) {
                    String ssid = wi.getSSID() == null ? "" : wi.getSSID().replace("\"", "");
                    b.append("\"ssid\":").append(q(ssid)).append(",");
                    b.append("\"bssid\":").append(q(wi.getBSSID() == null ? "" : wi.getBSSID())).append(",");
                    b.append("\"rssi\":").append(wi.getRssi()).append(",");
                    b.append("\"linkSpeed\":").append(wi.getLinkSpeed()).append(",");
                    b.append("\"frequency\":").append(wi.getFrequency()).append(",");
                    b.append("\"ip\":").append(q(ipStr(wi.getIpAddress()))).append(",");
                }
                if (dh != null) {
                    b.append("\"gateway\":").append(q(ipStr(dh.gateway))).append(",");
                    b.append("\"netmask\":").append(q(ipStr(dh.netmask))).append(",");
                    b.append("\"dns1\":").append(q(ipStr(dh.dns1))).append(",");
                    b.append("\"dns2\":").append(q(ipStr(dh.dns2))).append(",");
                    b.append("\"server\":").append(q(ipStr(dh.serverAddress))).append(",");
                    b.append("\"lease\":").append(dh.leaseDuration).append(",");
                }
            } catch (Throwable ignored) {
            }
            try {
                ConnectivityManager cm = (ConnectivityManager)
                        getSystemService(Context.CONNECTIVITY_SERVICE);
                NetworkInfo ni = cm.getActiveNetworkInfo();
                b.append("\"connected\":").append(ni != null && ni.isConnected()).append(",");
                b.append("\"type\":").append(q(ni == null ? "无连接" : ni.getTypeName())).append(",");
                b.append("\"subtype\":").append(q(ni == null || ni.getSubtypeName() == null
                        ? "" : ni.getSubtypeName())).append(",");
                b.append("\"roaming\":").append(ni != null && ni.isRoaming()).append(",");
                b.append("\"metered\":").append(cm.isActiveNetworkMetered()).append(",");
                b.append("\"vpn\":").append(ni != null
                        && ni.getType() == ConnectivityManager.TYPE_VPN).append(",");
            } catch (Throwable ignored) {
            }
            b.append("\"proxy\":").append(q(System.getProperty("http.proxyHost", "")));
            return b.append("}").toString();
        }

        private boolean usageGranted() {
            try {
                AppOpsManager aom = (AppOpsManager) getSystemService(Context.APP_OPS_SERVICE);
                return aom.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS,
                        android.os.Process.myUid(), getPackageName())
                        == AppOpsManager.MODE_ALLOWED;
            } catch (Throwable t) {
                return false;
            }
        }

        /** 最近 7 天应用前台使用时长排行。 */
        @JavascriptInterface
        public String usageStats() {
            boolean ok = usageGranted();
            StringBuilder b = new StringBuilder("{\"granted\":").append(ok).append(",\"apps\":[");
            if (ok) {
                try {
                    UsageStatsManager usm = (UsageStatsManager)
                            getSystemService(Context.USAGE_STATS_SERVICE);
                    long end = System.currentTimeMillis();
                    List<UsageStats> list = usm.queryUsageStats(
                            UsageStatsManager.INTERVAL_DAILY, end - 7L * 86400000L, end);
                    Map<String, long[]> agg = new HashMap<String, long[]>();
                    if (list != null) {
                        for (int i = 0; i < list.size(); i++) {
                            UsageStats u = list.get(i);
                            long[] v = agg.get(u.getPackageName());
                            if (v == null) {
                                v = new long[]{0L, 0L};
                                agg.put(u.getPackageName(), v);
                            }
                            v[0] += u.getTotalTimeInForeground();
                            if (u.getLastTimeUsed() > v[1]) v[1] = u.getLastTimeUsed();
                        }
                    }
                    List<String> keys = new ArrayList<String>(agg.keySet());
                    Collections.sort(keys, new Comparator<String>() {
                        public int compare(String a, String c) {
                            return Long.compare(agg.get(c)[0], agg.get(a)[0]);
                        }
                    });
                    PackageManager pm = getPackageManager();
                    int n = Math.min(keys.size(), 30);
                    for (int i = 0; i < n; i++) {
                        String k = keys.get(i);
                        long[] v = agg.get(k);
                        if (v[0] <= 0) continue;
                        String name = k;
                        try {
                            name = String.valueOf(pm.getApplicationInfo(k, 0).loadLabel(pm));
                        } catch (Throwable ignored) {
                        }
                        if (i > 0) b.append(",");
                        b.append("{\"n\":").append(q(name))
                                .append(",\"p\":").append(q(k))
                                .append(",\"ms\":").append(v[0])
                                .append(",\"last\":").append(v[1]).append("}");
                    }
                } catch (Throwable ignored) {
                }
            }
            return b.append("]}").toString();
        }

        @JavascriptInterface
        public void openUsageSettings() {
            try {
                startActivity(new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                toast("请开启「星野调度」的使用情况访问权限");
            } catch (Throwable t) {
                try {
                    startActivity(new Intent(Settings.ACTION_SETTINGS)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (Throwable ignored) {
                }
            }
        }

        // ---------- v5：模块系统与进阶数据 ----------

        @JavascriptInterface
        public void requestPhonePermission() {
            if (Build.VERSION.SDK_INT >= 23) {
                try {
                    if (MainActivity.this.checkSelfPermission(
                            android.Manifest.permission.READ_PHONE_STATE)
                            != PackageManager.PERMISSION_GRANTED) {
                        MainActivity.this.requestPermissions(new String[]{
                                android.Manifest.permission.READ_PHONE_STATE}, 2003);
                        toast("已申请电话状态权限，授权后刷新即可");
                    } else {
                        toast("已授予电话状态权限");
                    }
                } catch (Throwable ignored) {
                }
            }
        }

        /** 运行中的进程（含 PSS 内存）与服务列表。 */
        @JavascriptInterface
        public String procInfo() {
            StringBuilder b = new StringBuilder("{");
            try {
                ActivityManager am = (ActivityManager) getSystemService(Context.ACTIVITY_SERVICE);
                List<ActivityManager.RunningAppProcessInfo> ps = am.getRunningAppProcesses();
                List<Object[]> rows = new ArrayList<Object[]>();
                if (ps != null) {
                    int n = Math.min(ps.size(), 60);
                    int[] pids = new int[n];
                    for (int i = 0; i < n; i++) pids[i] = ps.get(i).pid;
                    android.os.Debug.MemoryInfo[] mem = am.getProcessMemoryInfo(pids);
                    for (int i = 0; i < n; i++) {
                        ActivityManager.RunningAppProcessInfo p = ps.get(i);
                        long pss = (mem != null && i < mem.length && mem[i] != null)
                                ? mem[i].getTotalPss() * 1024L : 0L;
                        StringBuilder pk = new StringBuilder();
                        if (p.pkgList != null) {
                            for (int j = 0; j < p.pkgList.length; j++) {
                                if (j > 0) pk.append(", ");
                                pk.append(p.pkgList[j]);
                            }
                        }
                        rows.add(new Object[]{p.processName, Integer.valueOf(p.pid),
                                Integer.valueOf(p.uid), Integer.valueOf(p.importance),
                                Long.valueOf(pss), pk.toString()});
                    }
                }
                Collections.sort(rows, new Comparator<Object[]>() {
                    public int compare(Object[] a, Object[] c) {
                        return Long.compare(((Long) c[4]).longValue(), ((Long) a[4]).longValue());
                    }
                });
                b.append("\"procCount\":").append(ps == null ? 0 : ps.size()).append(",\"procs\":[");
                for (int i = 0; i < rows.size(); i++) {
                    Object[] r = rows.get(i);
                    if (i > 0) b.append(",");
                    b.append("{\"n\":").append(q((String) r[0]))
                            .append(",\"pid\":").append(r[1])
                            .append(",\"uid\":").append(r[2])
                            .append(",\"imp\":").append(r[3])
                            .append(",\"pss\":").append(r[4])
                            .append(",\"pkgs\":").append(q((String) r[5])).append("}");
                }
                b.append("],");
                List<ActivityManager.RunningServiceInfo> sv = am.getRunningServices(120);
                b.append("\"serviceCount\":").append(sv == null ? 0 : sv.size())
                        .append(",\"services\":[");
                if (sv != null) {
                    for (int i = 0; i < sv.size(); i++) {
                        ActivityManager.RunningServiceInfo s = sv.get(i);
                        if (i > 0) b.append(",");
                        String cn = s.service == null ? "" : s.service.getClassName();
                        String sp = s.service == null ? "" : s.service.getPackageName();
                        b.append("{\"n\":").append(q(cn))
                                .append(",\"p\":").append(q(sp))
                                .append(",\"pid\":").append(s.pid)
                                .append(",\"clients\":").append(s.clientCount).append("}");
                    }
                }
                b.append("],\"mem\":").append(memJson()).append(",");
            } catch (Throwable t) {
                b.append("\"err\":").append(q(String.valueOf(t))).append(",");
            }
            return b.append("\"ok\":true}").toString();
        }

        /** 硬件标识、SIM / 蓝牙、挂载点与环境变量。 */
        @JavascriptInterface
        public String hwInfo() {
            StringBuilder b = new StringBuilder("{");
            try {
                b.append("\"androidId\":").append(q(Settings.Secure.getString(
                        getContentResolver(), Settings.Secure.ANDROID_ID))).append(",");
            } catch (Throwable t) {
                b.append("\"androidId\":").append(q("不可读")).append(",");
            }
            try {
                b.append("\"serial\":").append(q(Build.VERSION.SDK_INT >= 26
                        ? Build.getSerial() : Build.SERIAL)).append(",");
            } catch (Throwable t) {
                b.append("\"serial\":").append(q("需电话权限")).append(",");
            }
            b.append("\"radio\":").append(q(Build.getRadioVersion() == null
                    ? "—" : Build.getRadioVersion())).append(",");
            StringBuilder ab = new StringBuilder();
            try {
                String[] as = Build.SUPPORTED_ABIS;
                for (int i = 0; i < as.length; i++) {
                    if (i > 0) ab.append(" / ");
                    ab.append(as[i]);
                }
            } catch (Throwable ignored) {
            }
            b.append("\"abis\":").append(q(ab.length() > 0 ? ab.toString() : Build.CPU_ABI)).append(",");
            b.append("\"phonePerm\":").append(Build.VERSION.SDK_INT >= 23
                    && MainActivity.this.checkSelfPermission(
                    android.Manifest.permission.READ_PHONE_STATE)
                    == PackageManager.PERMISSION_GRANTED).append(",");
            try {
                android.telephony.TelephonyManager tm = (android.telephony.TelephonyManager)
                        getSystemService(Context.TELEPHONY_SERVICE);
                b.append("\"simState\":").append(q(simState(tm.getSimState()))).append(",");
                b.append("\"simOperator\":").append(q(tm.getSimOperator() == null
                        ? "" : tm.getSimOperator())).append(",");
                b.append("\"simOperatorName\":").append(q(tm.getSimOperatorName() == null
                        ? "" : tm.getSimOperatorName())).append(",");
                b.append("\"networkOperator\":").append(q(tm.getNetworkOperatorName() == null
                        ? "" : tm.getNetworkOperatorName())).append(",");
                b.append("\"phoneType\":").append(q(tm.getPhoneType()
                        == android.telephony.TelephonyManager.PHONE_TYPE_GSM ? "GSM"
                        : tm.getPhoneType() == android.telephony.TelephonyManager.PHONE_TYPE_CDMA
                        ? "CDMA" : "无 / 未知")).append(",");
                b.append("\"roaming\":").append(tm.isNetworkRoaming()).append(",");
            } catch (Throwable t) {
                b.append("\"simState\":").append(q("需电话权限")).append(",");
            }
            try {
                android.bluetooth.BluetoothAdapter ba =
                        android.bluetooth.BluetoothAdapter.getDefaultAdapter();
                b.append("\"btExist\":").append(ba != null).append(",");
                b.append("\"btEnabled\":").append(ba != null && ba.isEnabled()).append(",");
                b.append("\"btName\":").append(q(ba == null || ba.getName() == null
                        ? "—" : ba.getName())).append(",");
            } catch (Throwable ignored) {
                b.append("\"btExist\":false,");
            }
            try {
                if (Build.VERSION.SDK_INT >= 26) {
                    android.content.pm.PackageInfo wv = android.webkit.WebView
                            .getCurrentWebViewPackage();
                    b.append("\"webview\":").append(q(wv == null ? "—"
                            : (wv.packageName + " " + (wv.versionName == null ? "" : wv.versionName))))
                            .append(",");
                } else {
                    b.append("\"webview\":").append(q("系统组件（Android 8 以下）")).append(",");
                }
            } catch (Throwable ignored) {
                b.append("\"webview\":").append(q("—")).append(",");
            }
            b.append("\"mounts\":").append(q(readProc("/proc/mounts", 70))).append(",");
            String[] ek = {"PATH", "ANDROID_ROOT", "ANDROID_DATA", "EXTERNAL_STORAGE",
                    "BOOTCLASSPATH", "LD_LIBRARY_PATH"};
            StringBuilder ev = new StringBuilder();
            for (int i = 0; i < ek.length; i++) {
                String v = System.getenv(ek[i]);
                if (v == null) continue;
                if (ev.length() > 0) ev.append("\n");
                if (v.length() > 300) v = v.substring(0, 300) + "…";
                ev.append(ek[i]).append("=").append(v);
            }
            b.append("\"env\":").append(q(ev.toString())).append(",");
            b.append("\"thermal\":").append(q(readFirstLine(
                    "/sys/class/thermal/thermal_zone0/temp"))).append(",");
            b.append("\"bootloader\":").append(q(Build.BOOTLOADER)).append(",");
            b.append("\"buildType\":").append(q(Build.TYPE)).append(",");
            b.append("\"buildTags\":").append(q(Build.TAGS)).append(",");
            b.append("\"buildUser\":").append(q(Build.USER)).append(",");
            b.append("\"buildHost\":").append(q(Build.HOST)).append(",");
            b.append("\"locale\":").append(q(Locale.getDefault().toString())).append(",");
            b.append("\"timezone\":").append(q(TimeZone.getDefault().getID()));
            return b.append("}").toString();
        }

        /** 已安装应用按 targetSdk 分布统计。 */
        @JavascriptInterface
        public String sdkStats() {
            PackageManager pm = getPackageManager();
            Map<Integer, Integer> targets = new HashMap<Integer, Integer>();
            List<Object[]> legacy = new ArrayList<Object[]>();
            int total = 0, user = 0, sys = 0, frozen = 0, launchable = 0, sum = 0;
            try {
                List<PackageInfo> list = pm.getInstalledPackages(0);
                total = list.size();
                for (int i = 0; i < list.size(); i++) {
                    PackageInfo pi = list.get(i);
                    ApplicationInfo ai = pi.applicationInfo;
                    boolean isSys = ai != null && (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
                    if (isSys) sys++; else user++;
                    int t = ai == null ? 0 : ai.targetSdkVersion;
                    Integer key = Integer.valueOf(t > 0 ? t : -1);
                    Integer c = targets.get(key);
                    targets.put(key, Integer.valueOf(c == null ? 1 : c.intValue() + 1));
                    if (t > 0) sum += t;
                    if (pm.getLaunchIntentForPackage(pi.packageName) != null) launchable++;
                    try {
                        int es = pm.getApplicationEnabledSetting(pi.packageName);
                        if (es == PackageManager.COMPONENT_ENABLED_STATE_DISABLED
                                || es == PackageManager.COMPONENT_ENABLED_STATE_DISABLED_USER
                                || es == PackageManager.COMPONENT_ENABLED_STATE_DISABLED_UNTIL_USED)
                            frozen++;
                    } catch (Throwable ignored) {
                    }
                    if (t > 0 && t <= 28) {
                        String n = pi.packageName;
                        try {
                            n = String.valueOf(ai.loadLabel(pm));
                        } catch (Throwable ignored) {
                        }
                        legacy.add(new Object[]{n, pi.packageName, Integer.valueOf(t)});
                    }
                }
            } catch (Throwable ignored) {
            }
            List<Integer> keys = new ArrayList<Integer>(targets.keySet());
            Collections.sort(keys);
            Collections.sort(legacy, new Comparator<Object[]>() {
                public int compare(Object[] a, Object[] c) {
                    return ((Integer) a[2]).intValue() - ((Integer) c[2]).intValue();
                }
            });
            StringBuilder b = new StringBuilder("{");
            b.append("\"total\":").append(total).append(",");
            b.append("\"user\":").append(user).append(",");
            b.append("\"sys\":").append(sys).append(",");
            b.append("\"frozen\":").append(frozen).append(",");
            b.append("\"launchable\":").append(launchable).append(",");
            b.append("\"avg\":").append(total > 0 ? String.format(Locale.US, "%.1f",
                    (double) sum / Math.max(1, total)) : "0").append(",");
            b.append("\"buckets\":[");
            for (int i = 0; i < keys.size(); i++) {
                int k = keys.get(i).intValue();
                if (i > 0) b.append(",");
                b.append("{\"k\":").append(k < 0 ? "\"未声明\"" : String.valueOf(k))
                        .append(",\"v\":").append(targets.get(keys.get(i))).append("}");
            }
            b.append("],\"legacy\":[");
            int n = Math.min(legacy.size(), 30);
            for (int i = 0; i < n; i++) {
                Object[] r = legacy.get(i);
                if (i > 0) b.append(",");
                b.append("{\"n\":").append(q((String) r[0]))
                        .append(",\"p\":").append(q((String) r[1]))
                        .append(",\"t\":").append(r[2]).append("}");
            }
            b.append("],\"legacyCount\":").append(legacy.size()).append("}");
            return b.toString();
        }

        /** 查询某应用每项申请权限的实际授予状态。 */
        @JavascriptInterface
        public String appPermStates(String pkg) {
            PackageManager pm = getPackageManager();
            StringBuilder b = new StringBuilder("{\"ok\":true,\"items\":[");
            try {
                PackageInfo pi = pm.getPackageInfo(pkg, PackageManager.GET_PERMISSIONS);
                String[] ps = pi.requestedPermissions;
                if (ps != null) {
                    for (int i = 0; i < ps.length; i++) {
                        if (i > 0) b.append(",");
                        boolean g = pm.checkPermission(ps[i], pkg)
                                == PackageManager.PERMISSION_GRANTED;
                        b.append("{\"p\":").append(q(ps[i])).append(",\"g\":").append(g).append("}");
                    }
                }
            } catch (Throwable t) {
                b.append("],\"err\":").append(q(String.valueOf(t))).append(",\"ok\":false");
                return b.append("}").toString();
            }
            return b.append("]}").toString();
        }

        /** 本应用已固定的桌面快捷方式。 */
        @JavascriptInterface
        public String shortcutList() {
            StringBuilder b = new StringBuilder("{\"supported\":")
                    .append(Build.VERSION.SDK_INT >= 25).append(",\"items\":[");
            if (Build.VERSION.SDK_INT >= 25) {
                try {
                    android.content.pm.ShortcutManager sm = (android.content.pm.ShortcutManager)
                            getSystemService(Context.SHORTCUT_SERVICE);
                    List<android.content.pm.ShortcutInfo> all =
                            new ArrayList<android.content.pm.ShortcutInfo>();
                    try {
                        all.addAll(sm.getPinnedShortcuts());
                    } catch (Throwable ignored) {
                    }
                    try {
                        all.addAll(sm.getDynamicShortcuts());
                    } catch (Throwable ignored) {
                    }
                    for (int i = 0; i < all.size(); i++) {
                        android.content.pm.ShortcutInfo s = all.get(i);
                        if (i > 0) b.append(",");
                        b.append("{\"n\":").append(q(String.valueOf(s.getShortLabel())))
                                .append(",\"id\":").append(q(s.getId()))
                                .append(",\"enabled\":").append(s.isEnabled())
                                .append(",\"pinned\":").append(s.isPinned()).append("}");
                    }
                } catch (Throwable ignored) {
                }
            }
            return b.append("]}").toString();
        }

        /** 异步扫描外部存储中最大的文件。 */
        @JavascriptInterface
        public void bigFiles(final String path, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String root = Environment.getExternalStorageDirectory().getAbsolutePath();
                    File dir = new File(path == null || path.length() == 0 ? root : path);
                    if (!dir.getAbsolutePath().startsWith(root)) dir = new File(root);
                    final List<Object[]> top = new ArrayList<Object[]>();
                    final int[] count = new int[]{0};
                    collectBig(dir, top, count, 0);
                    Collections.sort(top, new Comparator<Object[]>() {
                        public int compare(Object[] a, Object[] c) {
                            return Long.compare(((Long) c[2]).longValue(),
                                    ((Long) a[2]).longValue());
                        }
                    });
                    StringBuilder b = new StringBuilder("{\"ok\":true,\"path\":")
                            .append(q(dir.getAbsolutePath()))
                            .append(",\"scanned\":").append(count[0]).append(",\"items\":[");
                    int n = Math.min(top.size(), 40);
                    for (int i = 0; i < n; i++) {
                        Object[] r = top.get(i);
                        if (i > 0) b.append(",");
                        b.append("{\"n\":").append(q((String) r[0]))
                                .append(",\"p\":").append(q((String) r[1]))
                                .append(",\"s\":").append(r[2]).append("}");
                    }
                    b.append("]}");
                    js("window.__onBigFiles&&window.__onBigFiles(" + q(id) + "," + b.toString() + ")");
                }
            }).start();
        }

        /** 读取本机文本文件（用于从文件导入模块包 / 社区分享码）。 */
        @JavascriptInterface
        public String readText(String path) {
            try {
                if (path == null || path.length() == 0) {
                    return "{\"ok\":false,\"err\":\"路径为空\"}";
                }
                File f = new File(path);
                if (!f.isFile()) {
                    return "{\"ok\":false,\"err\":\"不是有效文件\"}";
                }
                if (f.length() > 2 * 1024 * 1024) {
                    return "{\"ok\":false,\"err\":\"文件过大（上限 2MB）\"}";
                }
                StringBuilder sb = new StringBuilder();
                BufferedReader br = new BufferedReader(new InputStreamReader(
                        new FileInputStream(f), "UTF-8"));
                try {
                    char[] buf = new char[2048];
                    int n;
                    while ((n = br.read(buf)) > 0) sb.append(buf, 0, n);
                } finally {
                    try { br.close(); } catch (Throwable ignored) {}
                }
                return "{\"ok\":true,\"text\":" + q(sb.toString())
                        + ",\"size\":" + f.length() + "}";
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
        }

        /** 用系统浏览器打开链接（自定义模块可指向网页）。 */
        @JavascriptInterface
        public void openUrl(String url) {
            try {
                if (url == null || url.length() == 0) {
                    toast("链接为空");
                    return;
                }
                if (!url.startsWith("http://") && !url.startsWith("https://")) {
                    toast("仅支持 http / https 链接");
                    return;
                }
                Intent i = new Intent(Intent.ACTION_VIEW, android.net.Uri.parse(url));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Throwable t) {
                toast("无法打开链接，请检查是否有浏览器");
            }
        }

        // ---------- v7：硬件实验室 ----------

        /** 采样各传感器第一批实时读数（最多等待 1.2 秒，无网络、无持久监听）。 */
        @JavascriptInterface
        public String sensorSample() {
            List<Sensor> sensors = sensorList();
            final Map<Integer, float[]> vals =
                    Collections.synchronizedMap(new HashMap<Integer, float[]>());
            HandlerThread ht = null;
            try {
                SensorManager sm = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
                ht = new HandlerThread("tb_sensor_sample");
                ht.start();
                Handler handler = new Handler(ht.getLooper());
                final CountDownLatch latch =
                        new CountDownLatch(Math.min(sensors.size(), 24));
                SensorEventListener l = new SensorEventListener() {
                    public void onSensorChanged(SensorEvent e) {
                        if (e == null || e.sensor == null || e.values == null) return;
                        Integer k = Integer.valueOf(e.sensor.getType());
                        if (!vals.containsKey(k)) {
                            float[] v = new float[e.values.length];
                            System.arraycopy(e.values, 0, v, 0, v.length);
                            vals.put(k, v);
                            latch.countDown();
                        }
                    }
                    public void onAccuracyChanged(Sensor s, int a) {}
                };
                for (int i = 0; i < sensors.size(); i++) {
                    try {
                        sm.registerListener(l, sensors.get(i),
                                SensorManager.SENSOR_DELAY_NORMAL, handler);
                    } catch (Throwable ignored) {
                    }
                }
                try {
                    latch.await(1200, TimeUnit.MILLISECONDS);
                } catch (Throwable ignored) {
                }
                try { sm.unregisterListener(l); } catch (Throwable ignored) {}
            } catch (Throwable ignored) {
            } finally {
                if (ht != null) {
                    try { ht.quitSafely(); } catch (Throwable ignored) {}
                }
            }
            StringBuilder b = new StringBuilder("{\"ok\":true,\"items\":[");
            int got = 0;
            for (int i = 0; i < sensors.size(); i++) {
                Sensor s = sensors.get(i);
                float[] v = vals.get(Integer.valueOf(s.getType()));
                if (v == null) continue;
                if (got > 0) b.append(",");
                b.append("{\"n\":").append(q(s.getName()))
                        .append(",\"vendor\":").append(q(String.valueOf(s.getVendor())))
                        .append(",\"type\":").append(s.getType())
                        .append(",\"max\":").append(s.getMaximumRange())
                        .append(",\"res\":").append(s.getResolution())
                        .append(",\"power\":").append(s.getPower())
                        .append(",\"vals\":[");
                for (int j = 0; j < v.length && j < 8; j++) {
                    if (j > 0) b.append(",");
                    b.append(String.format(Locale.US, "%.4f", v[j]));
                }
                b.append("]}");
                got++;
            }
            b.append("],\"total\":").append(sensors.size())
                    .append(",\"sampled\":").append(got).append("}");
            return b.toString();
        }

        /** 播放指定频率的正弦提示音，用于扬声器 / 听筒简易测试。 */
        @JavascriptInterface
        public void beep(final int freq, final int ms) {
            new Thread(new Runnable() {
                public void run() {
                    AudioTrack at = null;
                    try {
                        int rate = 44100;
                        int dur = Math.max(60, Math.min(ms, 1800));
                        int n = dur * rate / 1000;
                        short[] buf = new short[n];
                        double f = Math.max(80, Math.min(freq, 8000));
                        int fade = Math.max(1, rate / 100);
                        for (int i = 0; i < n; i++) {
                            double env = Math.min(1.0, (double) i / fade)
                                    * Math.min(1.0, (double) (n - i) / fade);
                            buf[i] = (short) (Math.sin(2 * Math.PI * f * i / rate)
                                    * env * 11000);
                        }
                        at = new AudioTrack(AudioManager.STREAM_MUSIC, rate,
                                AudioFormat.CHANNEL_OUT_MONO,
                                AudioFormat.ENCODING_PCM_16BIT,
                                n * 2, AudioTrack.MODE_STATIC);
                        at.write(buf, 0, n);
                        at.play();
                        Thread.sleep(dur + 60);
                    } catch (Throwable ignored) {
                    } finally {
                        if (at != null) {
                            try { at.release(); } catch (Throwable ignored) {}
                        }
                    }
                }
            }).start();
        }

        /** 振动测试。 */
        @JavascriptInterface
        public void vibrate(long ms) {
            try {
                Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v == null || !v.hasVibrator()) {
                    toast("设备不支持振动");
                    return;
                }
                long d = Math.max(30, Math.min(ms, 2000));
                if (Build.VERSION.SDK_INT >= 26) {
                    v.vibrate(VibrationEffect.createOneShot(d,
                            VibrationEffect.DEFAULT_AMPLITUDE));
                } else {
                    v.vibrate(d);
                }
                toast("已振动 " + d + " ms");
            } catch (Throwable t) {
                toast("振动不可用");
            }
        }

        /** 按扩展名统计外部存储占用（异步，只读）。 */
        @JavascriptInterface
        public void storageByType(final String path, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String root = Environment.getExternalStorageDirectory().getAbsolutePath();
                    File dir = new File(path == null || path.length() == 0 ? root : path);
                    if (!dir.getAbsolutePath().startsWith(root)) dir = new File(root);
                    final File start = dir;
                    final Map<String, long[]> m = new HashMap<String, long[]>();
                    final long[] total = new long[]{0L, 0L};
                    walkTypes(start, m, total, 0);
                    List<Map.Entry<String, long[]>> rows =
                            new ArrayList<Map.Entry<String, long[]>>(m.entrySet());
                    Collections.sort(rows, new Comparator<Map.Entry<String, long[]>>() {
                        public int compare(Map.Entry<String, long[]> a,
                                           Map.Entry<String, long[]> c) {
                            return Long.compare(c.getValue()[0], a.getValue()[0]);
                        }
                    });
                    long shown = 0;
                    StringBuilder b = new StringBuilder("{\"ok\":true,\"path\":")
                            .append(q(start.getAbsolutePath()))
                            .append(",\"files\":").append(total[1])
                            .append(",\"bytes\":").append(total[0])
                            .append(",\"items\":[");
                    int n = Math.min(rows.size(), 14);
                    for (int i = 0; i < n; i++) {
                        Map.Entry<String, long[]> e = rows.get(i);
                        if (i > 0) b.append(",");
                        b.append("{\"k\":").append(q(e.getKey()))
                                .append(",\"s\":").append(e.getValue()[0])
                                .append(",\"c\":").append(e.getValue()[1]).append("}");
                        shown += e.getValue()[0];
                    }
                    b.append("],\"other\":").append(Math.max(0, total[0] - shown))
                            .append(",\"groups\":").append(rows.size()).append("}");
                    js("window.__onStorageTypes&&window.__onStorageTypes("
                            + q(id) + "," + b.toString() + ")");
                }
            }).start();
        }

        // ---------- v8：联网社区桥接 / 网络诊断 ----------

        /**
         * 通用 HTTP 请求桥接。WebView 直接 fetch 局域网地址会遇到跨域与明文限制，
         * 改由原生发起，结果通过 __onHttp 回调给前端。仅允许 http / https。
         */
        @JavascriptInterface
        public void httpApi(final String url, final String method,
                            final String body, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String payload;
                    HttpURLConnection c = null;
                    try {
                        if (url == null || (!url.startsWith("http://")
                                && !url.startsWith("https://"))) {
                            payload = "{\"ok\":false,\"code\":0,\"err\":\"仅支持 http / https\"}";
                        } else {
                            String m = method == null ? "GET" : method.toUpperCase(Locale.US);
                            c = (HttpURLConnection) new URL(url).openConnection();
                            c.setRequestMethod(m);
                            c.setConnectTimeout(6000);
                            c.setReadTimeout(8000);
                            c.setRequestProperty("Accept", "application/json");
                            c.setRequestProperty("Content-Type",
                                    "application/json; charset=UTF-8");
                            c.setRequestProperty("User-Agent", "YuanbaoToolbox/8.0");
                            if (!"GET".equals(m) && !"HEAD".equals(m) && body != null) {
                                c.setDoOutput(true);
                                OutputStream os = c.getOutputStream();
                                try {
                                    os.write(body.getBytes("UTF-8"));
                                    os.flush();
                                } finally {
                                    try { os.close(); } catch (Throwable ignored) {}
                                }
                            }
                            int code = c.getResponseCode();
                            java.io.InputStream in = code >= 400
                                    ? c.getErrorStream() : c.getInputStream();
                            StringBuilder sb = new StringBuilder();
                            if (in != null) {
                                BufferedReader br = new BufferedReader(
                                        new InputStreamReader(in, "UTF-8"));
                                try {
                                    char[] buf = new char[2048];
                                    int n;
                                    while ((n = br.read(buf)) > 0) {
                                        sb.append(buf, 0, n);
                                        if (sb.length() > 400000) break;
                                    }
                                } finally {
                                    try { br.close(); } catch (Throwable ignored) {}
                                }
                            }
                            payload = "{\"ok\":" + (code >= 200 && code < 300)
                                    + ",\"code\":" + code
                                    + ",\"body\":" + q(sb.toString()) + "}";
                        }
                    } catch (Throwable t) {
                        String msg = String.valueOf(t);
                        if (msg.length() > 220) msg = msg.substring(0, 220);
                        payload = "{\"ok\":false,\"code\":0,\"err\":" + q(msg) + "}";
                    } finally {
                        if (c != null) {
                            try { c.disconnect(); } catch (Throwable ignored) {}
                        }
                    }
                    final String result = payload;
                    js("window.__onHttp&&window.__onHttp(" + q(id) + "," + result + ")");
                }
            }).start();
        }

        /** TCP 端口连通性探测（异步，IPv4 / 域名均可）。 */
        @JavascriptInterface
        public void netProbe(final String host, final int port, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String payload;
                    Socket s = null;
                    try {
                        String h = host == null ? "" : host.trim();
                        if (h.length() == 0) {
                            payload = "{\"ok\":false,\"err\":\"主机为空\"}";
                        } else {
                            int p = port <= 0 ? 80 : Math.min(port, 65535);
                            long t0 = System.currentTimeMillis();
                            String ip = InetAddress.getByName(h).getHostAddress();
                            s = new Socket();
                            s.connect(new InetSocketAddress(ip, p), 3000);
                            long rtt = System.currentTimeMillis() - t0;
                            payload = "{\"ok\":true,\"host\":" + q(h)
                                    + ",\"ip\":" + q(ip) + ",\"port\":" + p
                                    + ",\"rtt\":" + rtt + "}";
                        }
                    } catch (Throwable t) {
                        String msg = String.valueOf(t);
                        if (msg.length() > 180) msg = msg.substring(0, 180);
                        payload = "{\"ok\":false,\"err\":" + q(msg) + "}";
                    } finally {
                        if (s != null) {
                            try { s.close(); } catch (Throwable ignored) {}
                        }
                    }
                    final String result = payload;
                    js("window.__onNetProbe&&window.__onNetProbe(" + q(id) + ","
                            + result + ")");
                }
            }).start();
        }

        /** 导出已安装应用清单为 CSV 文本（不上传）。 */
        @JavascriptInterface
        public String appListCsv() {
            StringBuilder b = new StringBuilder("应用名,包名,版本,targetSdk,系统应用\n");
            try {
                PackageManager pm = getPackageManager();
                List<PackageInfo> list = pm.getInstalledPackages(0);
                for (int i = 0; i < list.size(); i++) {
                    PackageInfo pi = list.get(i);
                    String n = pi.packageName;
                    try {
                        ApplicationInfo ai = pi.applicationInfo;
                        CharSequence l = ai == null ? null : ai.loadLabel(pm);
                        if (l != null) n = l.toString();
                    } catch (Throwable ignored) {
                    }
                    boolean sys = pi.applicationInfo != null
                            && (pi.applicationInfo.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
                    int t = pi.applicationInfo == null ? 0 : pi.applicationInfo.targetSdkVersion;
                    b.append(csv(n)).append(',').append(csv(pi.packageName)).append(',')
                            .append(csv(pi.versionName == null ? "" : pi.versionName))
                            .append(',').append(t).append(',').append(sys ? "是" : "否")
                            .append('\n');
                }
            } catch (Throwable t) {
                b.append("# 读取失败: ").append(String.valueOf(t).replace(',', ' ')).append('\n');
            }
            return b.toString();
        }

        // ---------- v9：更多本机实用能力 ----------

        /** 计算文本的多算法摘要与编码（MD5 / SHA-1 / SHA-256 / Base64 / CRC 风格长度）。 */
        @JavascriptInterface
        public String hashText(String text) {
            String s = text == null ? "" : text;
            StringBuilder b = new StringBuilder("{");
            String[] algos = {"MD5", "SHA-1", "SHA-256", "SHA-512"};
            for (int i = 0; i < algos.length; i++) {
                String v;
                try {
                    MessageDigest md = MessageDigest.getInstance(algos[i]);
                    byte[] d = md.digest(s.getBytes("UTF-8"));
                    StringBuilder h = new StringBuilder();
                    for (int j = 0; j < d.length; j++) {
                        String x = Integer.toHexString(d[j] & 0xff);
                        if (x.length() == 1) h.append('0');
                        h.append(x);
                    }
                    v = h.toString();
                } catch (Throwable t) {
                    v = "不支持";
                }
                if (i > 0) b.append(",");
                b.append(q(algos[i])).append(":").append(q(v));
            }
            try {
                b.append(",\"base64\":").append(q(Base64.encodeToString(
                        s.getBytes("UTF-8"), Base64.NO_WRAP)));
            } catch (Throwable t) {
                b.append(",\"base64\":\"\"");
            }
            b.append(",\"bytes\":").append(s.getBytes().length)
                    .append(",\"chars\":").append(s.length());
            return b.append("}").toString();
        }

        /** Wi-Fi 扫描结果（需定位权限，部分机型需开启定位开关）。 */
        @JavascriptInterface
        public String wifiScan() {
            StringBuilder b = new StringBuilder("{\"ok\":true,\"items\":[");
            try {
                WifiManager wm = (WifiManager) getApplicationContext()
                        .getSystemService(Context.WIFI_SERVICE);
                if (wm == null) {
                    return "{\"ok\":false,\"err\":\"Wi-Fi 服务不可用\"}";
                }
                List<android.net.wifi.ScanResult> rs;
                try {
                    rs = wm.getScanResults();
                } catch (Throwable t) {
                    return "{\"ok\":false,\"err\":" + q("扫描被拒绝，请检查定位权限与定位开关") + "}";
                }
                if (rs == null) rs = new ArrayList<android.net.wifi.ScanResult>();
                int n = Math.min(rs.size(), 60);
                for (int i = 0; i < n; i++) {
                    android.net.wifi.ScanResult r = rs.get(i);
                    if (i > 0) b.append(",");
                    String ssid = r.SSID == null ? "" : r.SSID;
                    b.append("{\"ssid\":").append(q(ssid))
                            .append(",\"bssid\":").append(q(r.BSSID == null ? "" : r.BSSID))
                            .append(",\"level\":").append(r.level)
                            .append(",\"freq\":").append(r.frequency)
                            .append(",\"caps\":").append(q(r.capabilities == null ? "" : r.capabilities))
                            .append("}");
                }
                b.append("],\"count\":").append(rs.size());
                try {
                    WifiInfo wi = wm.getConnectionInfo();
                    if (wi != null) {
                        b.append(",\"current\":").append(q(
                                wi.getSSID() == null ? "" : wi.getSSID().replace("\"", "")))
                                .append(",\"rssi\":").append(wi.getRssi())
                                .append(",\"linkSpeed\":").append(wi.getLinkSpeed());
                    }
                } catch (Throwable ignored) {
                }
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
            return b.append("}").toString();
        }

        /** 已配对蓝牙设备（不发起扫描，只读系统配对列表）。 */
        @JavascriptInterface
        public String btDevices() {
            StringBuilder b = new StringBuilder("{\"ok\":true,\"items\":[");
            try {
                BluetoothAdapter a = BluetoothAdapter.getDefaultAdapter();
                if (a == null) return "{\"ok\":false,\"err\":\"设备不支持蓝牙\"}";
                Set<BluetoothDevice> ds = a.getBondedDevices();
                int i = 0;
                for (BluetoothDevice d : ds) {
                    if (i > 0) b.append(",");
                    String n = "";
                    try { n = d.getName() == null ? "" : d.getName(); } catch (Throwable ignored) {}
                    b.append("{\"name\":").append(q(n))
                            .append(",\"addr\":").append(q(d.getAddress() == null ? "" : d.getAddress()))
                            .append(",\"type\":").append(d.getType())
                            .append(",\"bond\":").append(d.getBondState()).append("}");
                    i++;
                }
                b.append("],\"count\":").append(i)
                        .append(",\"enabled\":").append(a.isEnabled());
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
            return b.append("}").toString();
        }

        /** 读取本机 DNS / 网关等网络属性（补充 netProbe 的展示信息）。 */
        @JavascriptInterface
        public String linkInfo() {
            StringBuilder b = new StringBuilder("{");
            try {
                WifiManager wm = (WifiManager) getApplicationContext()
                        .getSystemService(Context.WIFI_SERVICE);
                DhcpInfo d = wm == null ? null : wm.getDhcpInfo();
                if (d != null) {
                    b.append("\"ip\":").append(q(intIp(d.ipAddress)))
                            .append(",\"gw\":").append(q(intIp(d.gateway)))
                            .append(",\"dns1\":").append(q(intIp(d.dns1)))
                            .append(",\"dns2\":").append(q(intIp(d.dns2)))
                            .append(",\"mask\":").append(q(intIp(d.netmask)))
                            .append(",\"lease\":").append(d.leaseDuration).append(",");
                }
            } catch (Throwable ignored) {
            }
            b.append("\"carrier\":").append(q(android.os.Build.MANUFACTURER))
                    .append(",\"model\":").append(q(android.os.Build.MODEL))
                    .append(",\"sdk\":").append(Build.VERSION.SDK_INT).append("}");
            return b.toString();
        }

        private String intIp(int v) {
            return (v & 0xff) + "." + ((v >> 8) & 0xff) + "."
                    + ((v >> 16) & 0xff) + "." + ((v >> 24) & 0xff);
        }

        // ---------- v10：内置配置加解密 / 水平仪传感器 ----------

        private String secKey() {
            return "YbToolbox-2026-LocalConfig-Key-9F3C";
        }

        /** 轻量配置加密：XOR + Base64。密钥只存在于原生层，页面与本地存储里只有密文。 */
        @JavascriptInterface
        public String secEncode(String plain) {
            try {
                byte[] d = (plain == null ? "" : plain).getBytes("UTF-8");
                byte[] k = secKey().getBytes("UTF-8");
                for (int i = 0; i < d.length; i++) d[i] = (byte) (d[i] ^ k[i % k.length]);
                return "YB1:" + Base64.encodeToString(d, Base64.NO_WRAP);
            } catch (Throwable t) {
                return "";
            }
        }

        @JavascriptInterface
        public String secDecode(String cipher) {
            try {
                if (cipher == null || !cipher.startsWith("YB1:")) return "";
                byte[] d = Base64.decode(cipher.substring(4), Base64.DEFAULT);
                byte[] k = secKey().getBytes("UTF-8");
                for (int i = 0; i < d.length; i++) d[i] = (byte) (d[i] ^ k[i % k.length]);
                return new String(d, "UTF-8");
            } catch (Throwable t) {
                return "";
            }
        }

        private SensorManager levelSm;
        private SensorEventListener levelLis;

        /** 连续读取加速度计，供水平仪使用；结果回调 window.__onLevel(id, {x,y,z})。 */
        @JavascriptInterface
        public void levelStart(final String id) {
            runOnUiThread(new Runnable() {
                public void run() {
                    levelStopInner();
                    SensorManager sm = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
                    Sensor ac = sm == null ? null : sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
                    if (sm == null || ac == null) {
                        js("window.__onLevel&&window.__onLevel(" + q(id) + ",null)");
                        return;
                    }
                    levelSm = sm;
                    levelLis = new SensorEventListener() {
                        public void onSensorChanged(SensorEvent e) {
                            js("window.__onLevel&&window.__onLevel(" + q(id)
                                    + ",{\"x\":" + e.values[0]
                                    + ",\"y\":" + e.values[1]
                                    + ",\"z\":" + e.values[2] + "})");
                        }
                        public void onAccuracyChanged(Sensor s, int a) {}
                    };
                    sm.registerListener(levelLis, ac, SensorManager.SENSOR_DELAY_UI);
                }
            });
        }

        @JavascriptInterface
        public void levelStop() {
            runOnUiThread(new Runnable() {
                public void run() { levelStopInner(); }
            });
        }

        private void levelStopInner() {
            if (levelSm != null && levelLis != null) {
                try { levelSm.unregisterListener(levelLis); } catch (Throwable ignored) {}
            }
            levelSm = null;
            levelLis = null;
        }

        // ---------- v14：下载中心 ----------

        private File dlDir() {
            File dir = null;
            try {
                dir = new File(Environment.getExternalStoragePublicDirectory(
                        Environment.DIRECTORY_DOWNLOADS), "星野调度");
                if (!dir.exists() && !dir.mkdirs()) dir = null;
                if (dir != null) {
                    File probe = new File(dir, ".write_test");
                    try {
                        writeText(probe, "ok");
                        probe.delete();
                    } catch (Throwable e) { dir = null; }
                }
            } catch (Throwable ignored) { dir = null; }
            if (dir == null) {
                dir = getExternalFilesDir("downloads");
                if (dir == null) dir = getFilesDir();
                if (!dir.exists() && !dir.mkdirs()) dir = getFilesDir();
            }
            return dir;
        }

        private String dlSafe(String s) {
            String v = (s == null ? "" : s).replaceAll(
                    "[^a-zA-Z0-9_\\-.\\u4e00-\\u9fa5]", "_");
            if (v.length() > 60) v = v.substring(0, 60);
            if (v.length() == 0) v = "文件";
            return v;
        }

        /** 把本机文本（报告 / 清单 / 快照）一键保存成文件。 */
        @JavascriptInterface
        public void saveDownload(final String name, final String text,
                                 final String ext, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    JSONObject o = new JSONObject();
                    try {
                        String e = (ext == null || ext.length() == 0) ? "txt" : ext;
                        if (!e.matches("[a-zA-Z0-9]{1,6}")) e = "txt";
                        String fn = "TBX_" + dlSafe(name) + "_"
                                + new java.text.SimpleDateFormat("yyyyMMdd_HHmmss",
                                        Locale.US).format(new java.util.Date())
                                + "." + e;
                        File dst = new File(dlDir(), fn);
                        writeText(dst, text == null ? "" : text);
                        o.put("ok", true).put("name", fn).put("path", dst.getAbsolutePath())
                         .put("size", dst.length()).put("time", System.currentTimeMillis())
                         .put("kind", "text");
                    } catch (Throwable x) {
                        try { o.put("ok", false).put("err", String.valueOf(x)); }
                        catch (Throwable ignored) {}
                    }
                    js("window.__onDownload&&window.__onDownload(" + q(id) + ","
                            + o.toString() + ")");
                }
            }).start();
        }

        /** 一键下载用户填写的 URL，写入 Download/星野调度。 */
        @JavascriptInterface
        public void downloadUrl(final String url, final String name, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    JSONObject o = new JSONObject();
                    java.net.HttpURLConnection c = null;
                    try {
                        String u = (url == null ? "" : url.trim());
                        if (!u.startsWith("http://") && !u.startsWith("https://"))
                            throw new IllegalArgumentException("只支持 http / https 地址");
                        java.net.URL target = new java.net.URL(u);
                        c = (java.net.HttpURLConnection) target.openConnection();
                        c.setConnectTimeout(12000);
                        c.setReadTimeout(20000);
                        c.setInstanceFollowRedirects(true);
                        c.setRequestProperty("User-Agent", "YuanbaoToolbox/14");
                        int code = c.getResponseCode();
                        if (code < 200 || code >= 300)
                            throw new IllegalStateException("服务端返回 " + code);
                        String guess = u.substring(u.lastIndexOf('/') + 1);
                        int qi = guess.indexOf('?');
                        if (qi >= 0) guess = guess.substring(0, qi);
                        String base = (name == null || name.trim().length() == 0)
                                ? guess : name.trim();
                        int dot = base.lastIndexOf('.');
                        String ext = (dot > 0 && dot < base.length() - 1)
                                ? base.substring(dot + 1) : "bin";
                        if (!ext.matches("[a-zA-Z0-9]{1,6}")) ext = "bin";
                        String stem = dot > 0 ? base.substring(0, dot) : base;
                        String fn = "TBX_" + dlSafe(stem) + "_"
                                + new java.text.SimpleDateFormat("yyyyMMdd_HHmmss",
                                        Locale.US).format(new java.util.Date())
                                + "." + ext;
                        File dst = new File(dlDir(), fn);
                        java.io.InputStream in = c.getInputStream();
                        java.io.FileOutputStream out = new java.io.FileOutputStream(dst);
                        long total = 0;
                        try {
                            byte[] buf = new byte[16384];
                            int n;
                            while ((n = in.read(buf)) > 0) {
                                out.write(buf, 0, n);
                                total += n;
                                if (total > 80L * 1024 * 1024)
                                    throw new IllegalStateException("文件超过 80MB 上限，已停止");
                            }
                            out.flush();
                        } finally {
                            try { in.close(); } catch (Throwable ignored) {}
                            try { out.close(); } catch (Throwable ignored) {}
                        }
                        o.put("ok", true).put("name", fn).put("path", dst.getAbsolutePath())
                         .put("size", dst.length()).put("time", System.currentTimeMillis())
                         .put("kind", "url").put("url", u);
                    } catch (Throwable x) {
                        try { o.put("ok", false).put("err", String.valueOf(x)); }
                        catch (Throwable ignored) {}
                    } finally {
                        if (c != null) { try { c.disconnect(); } catch (Throwable ignored) {} }
                    }
                    js("window.__onDownload&&window.__onDownload(" + q(id) + ","
                            + o.toString() + ")");
                }
            }).start();
        }

        /** 只列出本应用写出的 TBX_ 文件，不动用户其它下载内容。 */
        @JavascriptInterface
        public String listDownloads() {
            org.json.JSONArray a = new org.json.JSONArray();
            try {
                File[] fs = dlDir().listFiles();
                if (fs != null) {
                    for (int i = 0; i < fs.length; i++) {
                        File f = fs[i];
                        if (!f.isFile() || !f.getName().startsWith("TBX_")) continue;
                        JSONObject o = new JSONObject();
                        o.put("name", f.getName()).put("path", f.getAbsolutePath())
                         .put("size", f.length()).put("time", f.lastModified());
                        int p = f.getName().lastIndexOf('.');
                        o.put("ext", p > 0 ? f.getName().substring(p + 1) : "");
                        a.put(o);
                    }
                }
            } catch (Throwable ignored) {}
            try {
                return new JSONObject().put("ok", true)
                        .put("dir", dlDir().getAbsolutePath())
                        .put("files", a).toString();
            } catch (Throwable ignored) {
                return "{\"ok\":false,\"err\":\"读取失败\"}";
            }
        }

        @JavascriptInterface
        public String deleteDownload(String name) {
            try {
                File f = new File(dlDir(), dlSafe(name));
                if (!f.getName().startsWith("TBX_"))
                    return "{\"ok\":false,\"err\":\"只允许删除本应用生成的文件\"}";
                boolean ok = !f.exists() || f.delete();
                return new JSONObject().put("ok", ok).toString();
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
        }

        /** 分享：文本类直接发 EXTRA_TEXT，二进制文件在低版本用 EXTRA_STREAM。 */
        @JavascriptInterface
        public String shareDownload(String name) {
            try {
                File f = new File(dlDir(), dlSafe(name));
                if (!f.exists()) return "{\"ok\":false,\"err\":\"文件不存在\"}";
                String ext = "";
                int p = f.getName().lastIndexOf('.');
                if (p > 0) ext = f.getName().substring(p + 1).toLowerCase(Locale.US);
                boolean text = "txt".equals(ext) || "json".equals(ext)
                        || "csv".equals(ext) || "md".equals(ext) || "log".equals(ext);
                Intent i = new Intent(Intent.ACTION_SEND);
                if (text && f.length() < 512 * 1024) {
                    java.io.FileInputStream in = new java.io.FileInputStream(f);
                    java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                    try {
                        byte[] buf = new byte[8192];
                        int n;
                        while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                    } finally { try { in.close(); } catch (Throwable ignored) {} }
                    i.setType("text/plain");
                    i.putExtra(Intent.EXTRA_SUBJECT, f.getName());
                    i.putExtra(Intent.EXTRA_TEXT, new String(bo.toByteArray(), "UTF-8"));
                } else if (Build.VERSION.SDK_INT < 24) {
                    i.setType("*/*");
                    i.putExtra(Intent.EXTRA_STREAM, android.net.Uri.fromFile(f));
                } else {
                    return "{\"ok\":false,\"err\":\"二进制文件请到 Download/星野调度 目录打开，或复制路径后自行分享\"}";
                }
                startActivity(Intent.createChooser(i, "分享下载文件"));
                return "{\"ok\":true}";
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
        }

        /** v15：APK 下载完成后，登记到系统下载列表并调起安装界面。
         *  只处理本应用生成的 TBX_ 且 .apk 结尾的文件，绝不静默安装。 */
        @JavascriptInterface
        public String installApk(String name) {
            try {
                File f = new File(dlDir(), dlSafe(name));
                if (!f.getName().startsWith("TBX_") || !f.getName().toLowerCase(Locale.US).endsWith(".apk"))
                    return "{\"ok\":false,\"err\":\"只允许安装本应用下载的 APK 文件\"}";
                if (!f.exists()) return "{\"ok\":false,\"err\":\"文件不存在\"}";
                final String mime = "application/vnd.android.package-archive";
                android.net.Uri uri;
                if (Build.VERSION.SDK_INT < 24) {
                    uri = android.net.Uri.fromFile(f);
                } else {
                    android.app.DownloadManager dm = (android.app.DownloadManager)
                            getSystemService(Context.DOWNLOAD_SERVICE);
                    long id = dm.addCompletedDownload(
                            f.getName(), "星野调度 · " + f.getName(), true,
                            mime, f.getAbsolutePath(), f.length(), false);
                    uri = dm.getUriForDownloadedFile(id);
                }
                Intent i = new Intent(Intent.ACTION_VIEW);
                i.setDataAndType(uri, mime);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(i);
                return "{\"ok\":true}";
            } catch (Throwable x) {
                try {
                    File f = new File(dlDir(), dlSafe(name));
                    return new JSONObject().put("ok", false)
                            .put("err", "无法直接调起安装：" + x)
                            .put("path", f.getAbsolutePath()).toString();
                } catch (Throwable ignored) {
                    return "{\"ok\":false,\"err\":" + q(String.valueOf(x)) + "}";
                }
            }
        }

        /** 打开：低版本直接 file://，高版本返回路径让页面提示用户去下载目录。 */
        @JavascriptInterface
        public String openDownload(String name) {
            try {
                final File f = new File(dlDir(), dlSafe(name));
                if (!f.exists()) return "{\"ok\":false,\"err\":\"文件不存在\"}";
                if (Build.VERSION.SDK_INT >= 24) {
                    return new JSONObject().put("ok", false)
                            .put("err", "请到系统「下载 / 星野调度」目录打开")
                            .put("path", f.getAbsolutePath()).toString();
                }
                String ext = "";
                int p = f.getName().lastIndexOf('.');
                if (p > 0) ext = f.getName().substring(p + 1).toLowerCase(Locale.US);
                String mime = "text/plain";
                if ("json".equals(ext)) mime = "application/json";
                else if ("csv".equals(ext)) mime = "text/csv";
                else if ("apk".equals(ext)) mime = "application/vnd.android.package-archive";
                Intent i = new Intent(Intent.ACTION_VIEW);
                i.setDataAndType(android.net.Uri.fromFile(f), mime);
                startActivity(i);
                return "{\"ok\":true}";
            } catch (Throwable t) {
                return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
            }
        }

        /** 把模块配置 / 宏导出为文本文件，优先公共 Download。 */
        @JavascriptInterface
        public void exportText(final String name, final String text, final String id) {
            new Thread(new Runnable() {
                public void run() {
                    String payload;
                    try {
                        String fn = name.replaceAll("[^a-zA-Z0-9_\\-.\\u4e00-\\u9fa5]", "_");
                        if (!fn.endsWith(".json")) fn = fn + ".json";
                        File dst = null;
                        boolean fallback = false;
                        try {
                            File dir = new File(Environment.getExternalStoragePublicDirectory(
                                    Environment.DIRECTORY_DOWNLOADS), "星野调度");
                            if (!dir.exists() && !dir.mkdirs())
                                throw new IllegalStateException("无法创建下载目录");
                            dst = new File(dir, fn);
                            writeText(dst, text);
                        } catch (Throwable e) {
                            fallback = true;
                            File dir = getExternalFilesDir("backup");
                            if (dir == null) dir = getFilesDir();
                            if (!dir.exists() && !dir.mkdirs())
                                throw new IllegalStateException("无法创建备用目录");
                            dst = new File(dir, fn);
                            writeText(dst, text);
                        }
                        payload = "{\"ok\":true,\"path\":" + q(dst.getAbsolutePath())
                                + ",\"size\":" + dst.length()
                                + ",\"fallback\":" + fallback + "}";
                    } catch (Throwable t) {
                        payload = "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
                    }
                    js("window.__onExportText&&window.__onExportText(" + q(id) + ","
                            + payload + ")");
                }
            }).start();
        }
    }

    // ---------- 新增：helper ----------

    private static String csv(String s) {
        if (s == null) return "";
        String v = s.replace("\r", " ").replace("\n", " ").replace("\"", "'");
        if (v.indexOf(',') >= 0 || v.indexOf('"') >= 0) {
            return "\"" + v.replace("\"", "'") + "\"";
        }
        return v;
    }

    private static String simState(int s) {
        switch (s) {
            case 0: return "未知";
            case 1: return "无 SIM 卡";
            case 2: return "锁卡（需 PIN）";
            case 3: return "已锁（需 PUK）";
            case 4: return "需网络 PIN";
            case 5: return "就绪";
            case 6: return "未就绪";
            case 7: return "已禁用";
            case 8: return "卡错误";
            default: return "状态 " + s;
        }
    }

    /** 递归收集最大的若干文件，限制深度与文件数避免长时间占用。 */
    private static void collectBig(File dir, List<Object[]> top, int[] count, int depth) {
        if (dir == null || depth > 18 || count[0] > 60000) return;
        File[] fs = dir.listFiles();
        if (fs == null) return;
        for (int i = 0; i < fs.length; i++) {
            File f = fs[i];
            if (count[0] > 60000) return;
            try {
                if (f.isDirectory()) {
                    collectBig(f, top, count, depth + 1);
                } else {
                    count[0]++;
                    long sz = f.length();
                    if (sz < 1024 * 1024) continue; // 只记录 >= 1MB 的文件
                    top.add(new Object[]{f.getName(), f.getAbsolutePath(), Long.valueOf(sz)});
                    if (top.size() > 80) {
                        Collections.sort(top, new Comparator<Object[]>() {
                            public int compare(Object[] a, Object[] c) {
                                return Long.compare(((Long) c[2]).longValue(),
                                        ((Long) a[2]).longValue());
                            }
                        });
                        while (top.size() > 40) top.remove(top.size() - 1);
                    }
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static void walkTypes(File dir, Map<String, long[]> m, long[] total, int depth) {
        if (dir == null || depth > 18 || total[1] > 60000) return;
        File[] fs = dir.listFiles();
        if (fs == null) return;
        for (int i = 0; i < fs.length; i++) {
            File f = fs[i];
            if (total[1] > 60000) return;
            try {
                if (f.isDirectory()) {
                    walkTypes(f, m, total, depth + 1);
                } else {
                    String n = f.getName();
                    int p = n.lastIndexOf('.');
                    String ext = (p > 0 && p < n.length() - 1)
                            ? n.substring(p + 1).toLowerCase(Locale.US) : "无扩展名";
                    if (ext.length() > 8) ext = ext.substring(0, 8);
                    if (ext.length() == 0) ext = "无扩展名";
                    long[] v = m.get(ext);
                    if (v == null) {
                        v = new long[]{0L, 0L};
                        m.put(ext, v);
                    }
                    long sz = f.length();
                    v[0] += sz;
                    v[1]++;
                    total[0] += sz;
                    total[1]++;
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static void writeText(File dst, String text) throws Exception {
        FileOutputStream out = new FileOutputStream(dst);
        try {
            out.write(text.getBytes("UTF-8"));
            out.flush();
        } finally {
            try { out.close(); } catch (Throwable ignored) {}
        }
    }

    private static String fingerprint(byte[] data, String algo) {
        try {
            MessageDigest md = MessageDigest.getInstance(algo);
            byte[] d = md.digest(data);
            StringBuilder s = new StringBuilder();
            for (int i = 0; i < d.length; i++) {
                if (i > 0) s.append(':');
                s.append(String.format(Locale.US, "%02X", d[i] & 0xff));
            }
            return s.toString();
        } catch (Throwable t) {
            return "";
        }
    }

    private static String ipStr(int v) {
        if (v == 0) return "";
        return (v & 255) + "." + ((v >> 8) & 255) + "."
                + ((v >> 16) & 255) + "." + ((v >> 24) & 255);
    }

    private static void copyFile(File src, File dst) throws Exception {
        FileInputStream in = new FileInputStream(src);
        FileOutputStream out = new FileOutputStream(dst);
        try {
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            out.flush();
        } finally {
            try { in.close(); } catch (Throwable ignored) {}
            try { out.close(); } catch (Throwable ignored) {}
        }
    }

    private static void walkDir(File dir, long[] out, int depth) {
        if (dir == null || depth > 24 || out[1] > 60000) return;
        File[] fs = dir.listFiles();
        if (fs == null) return;
        for (int i = 0; i < fs.length; i++) {
            File f = fs[i];
            try {
                if (f.isDirectory()) {
                    walkDir(f, out, depth + 1);
                } else {
                    out[0] += f.length();
                    out[1]++;
                }
            } catch (Throwable ignored) {
            }
        }
    }

    // ---------- Shizuku ----------

    private boolean privEnabled() {
        try {
            return getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean(KEY_PRIV, true);
        } catch (Throwable t) {
            return true;
        }
    }

    private void setPrivEnabled(boolean on) {
        try {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                    .putBoolean(KEY_PRIV, on).apply();
        } catch (Throwable ignored) {
        }
    }

    /** 真正执行特权命令的开关：用户可在应用内随时停用/恢复。 */
    private boolean privActive() {
        return privEnabled() && shizukuGranted() && shizukuRunning();
    }

    private boolean shizukuInstalled() {
        try {
            getPackageManager().getPackageInfo(SHIZUKU_PKG, 0);
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    private boolean shizukuRunning() {
        try {
            return Shizuku.pingBinder();
        } catch (Throwable t) {
            return false;
        }
    }

    private boolean shizukuSystemGranted() {
        if (Build.VERSION.SDK_INT < 23) return true;
        try {
            return checkSelfPermission(SHIZUKU_PERM) == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private boolean shizukuGranted() {
        // Shizuku v11+ 由服务端决定授权；系统运行时权限由 Shizuku 管理器自动授予，
        // 不应作为前置判定，否则「始终允许」后页面仍显示未授权。
        try {
            return Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable t) {
            return shizukuSystemGranted();
        }
    }

    private boolean shizukuShouldShowRationale() {
        try {
            return Shizuku.shouldShowRequestPermissionRationale();
        } catch (Throwable ignored) {
            return false;
        }
    }

    private String shizukuJson() {
        int version = -1, uid = -1;
        boolean pre = false;
        try {
            version = Shizuku.getVersion();
        } catch (Throwable ignored) {
        }
        try {
            uid = Shizuku.getUid();
        } catch (Throwable ignored) {
        }
        try {
            pre = Shizuku.isPreV11();
        } catch (Throwable ignored) {
        }
        boolean installed = shizukuInstalled();
        boolean running = shizukuRunning();
        boolean granted = shizukuGranted();
        boolean sysGranted = shizukuSystemGranted();
        String hint;
        if (!installed) {
            hint = "未安装 Shizuku，点击安装后可用 ADB 级能力";
        } else if (!running) {
            hint = "Shizuku 服务未启动，请先在 Shizuku / Sui 中启动";
        } else if (!granted) {
            hint = shizukuShouldShowRationale()
                    ? "之前拒绝过授权，请点申请重新允许，或到 Shizuku 应用管理里放行"
                    : "服务已运行，点击「申请授权」会弹出 Shizuku 的「始终允许 / 拒绝」对话框";
        } else if (!sysGranted) {
            hint = "Shizuku 服务端已授权，但系统运行时权限未补齐，点「补齐系统权限」";
        } else if (!privEnabled()) {
            hint = "授权仍在，但本应用已停用特权，命令以普通权限运行";
        } else {
            hint = "已授权，可执行 ADB / Shell 级命令";
        }
        StringBuilder b = new StringBuilder("{");
        b.append("\"installed\":").append(installed).append(",");
        b.append("\"running\":").append(running).append(",");
        b.append("\"granted\":").append(granted).append(",");
        b.append("\"systemGranted\":").append(sysGranted).append(",");
        b.append("\"rationale\":").append(shizukuShouldShowRationale()).append(",");
        b.append("\"privEnabled\":").append(privEnabled()).append(",");
        b.append("\"version\":").append(version).append(",");
        b.append("\"uid\":").append(uid).append(",");
        b.append("\"preV11\":").append(pre).append(",");
        b.append("\"hint\":").append(q(hint));
        return b.append("}").toString();
    }

    // ---------- Shell ----------

    private static class Result {
        boolean ok = true;
        String mode = "app";
        String out = "";
        String err = "";
        int code = -1;
    }

    // ---------- v12：Root 授权与执行引擎 ----------

    private boolean hasPath(String[] paths) {
        for (int i = 0; i < paths.length; i++) {
            try { if (new java.io.File(paths[i]).exists()) return true; }
            catch (Throwable ignored) {}
        }
        return false;
    }

    private boolean pkgInstalled(String pkg) {
        try {
            getPackageManager().getPackageInfo(pkg, 0);
            return true;
        } catch (Throwable e) { return false; }
    }

    private String readProcess(String[] argv, int timeoutMs) {
        Process p = null;
        try {
            p = Runtime.getRuntime().exec(argv);
            final StringBuilder sb = new StringBuilder();
            final java.io.InputStream in = p.getInputStream();
            final Process fp = p;
            Thread rd = new Thread(new Runnable() {
                public void run() { readInto(in, sb); }
            });
            Thread waiter = new Thread(new Runnable() {
                public void run() { try { fp.waitFor(); } catch (Throwable ignored) {} }
            });
            rd.start();
            waiter.start();
            try { waiter.join(timeoutMs); } catch (Throwable ignored) {}
            if (waiter.isAlive()) {
                try { p.destroy(); } catch (Throwable ignored) {}
            }
            try { rd.join(600); } catch (Throwable ignored) {}
            return sb.toString().trim();
        } catch (Throwable e) {
            return "";
        } finally {
            if (p != null) { try { p.destroy(); } catch (Throwable ignored) {} }
        }
    }

    /** 静态扫描：不执行 su，因此不会触发 Root 管理器弹窗。 */
    private JSONObject rootScanJson() {
        JSONObject o = new JSONObject();
        String[] suPaths = {
            "/system/bin/su", "/system/xbin/su", "/sbin/su", "/su/bin/su",
            "/vendor/bin/su", "/data/adb/ksu/bin/su", "/data/adb/ap/bin/su",
            "/data/adb/magisk/su", "/debug_ramdisk/su", "/data/local/tmp/su"
        };
        String bin = "";
        for (int i = 0; i < suPaths.length; i++) {
            try {
                if (new java.io.File(suPaths[i]).exists()) { bin = suPaths[i]; break; }
            } catch (Throwable ignored) {}
        }
        if (bin.length() == 0) {
            String w = readProcess(new String[]{"sh", "-c",
                    "command -v su 2>/dev/null"}, 1500);
            if (w.length() > 0 && w.indexOf("not found") < 0
                    && w.indexOf("su") >= 0) bin = w.split("\n")[0].trim();
        }
        // v13：KernelSU / APatch 常不落 su 文件，改用管理器二进制与目录识别
        boolean magiskDir = hasPath(new String[]{"/data/adb/magisk", "/data/adb/magisk/magisk"});
        boolean ksuDir = hasPath(new String[]{"/data/adb/ksu", "/data/adb/ksud"});
        boolean apDir = hasPath(new String[]{"/data/adb/ap", "/data/adb/apd"});
        boolean magiskPkg = pkgInstalled("com.topjohnwu.magisk");
        boolean ksuPkg = pkgInstalled("me.weishu.kernelsu");
        boolean apPkg = pkgInstalled("me.bmax.apatch");
        boolean sui = pkgInstalled("me.weishu.sui")
                || hasPath(new String[]{"/system/xbin/sui", "/data/adb/sui"});
        String mgr = (rootGranted && !"未检测到".equals(rootManager))
                ? rootManager : "未检测到";
        if ("未检测到".equals(mgr) && (apPkg || apDir)) mgr = "APatch";
        else if ("未检测到".equals(mgr) && (ksuPkg || ksuDir)) mgr = "KernelSU";
        else if ("未检测到".equals(mgr) && (magiskPkg || magiskDir)) mgr = "Magisk";
        else if ("未检测到".equals(mgr) && sui) mgr = "Sui";
        // 有管理器迹象或已授权，都算 Root 环境可用（不依赖 su 文件是否存在）
        boolean envFound = bin.length() > 0 || mgr.equals("未检测到") == false
                || rootGranted || ksuDir || apDir || magiskDir;
        if (bin.length() > 0) rootBinary = bin;
        if (!"未检测到".equals(mgr)) rootManager = mgr;
        try {
            o.put("binary", bin.length() > 0 ? bin
                    : (rootBinary.length() > 0 ? rootBinary : "PATH 注入 / 内核 su"))
             .put("installed", envFound)
             .put("manager", mgr).put("granted", rootGranted)
             .put("uid", rootUid).put("enabled", rootEnabled)
             .put("magisk", magiskDir || magiskPkg)
             .put("ksu", ksuDir || ksuPkg)
             .put("apatch", apDir || apPkg)
             .put("sui", sui)
             .put("envFound", envFound)
             .put("engine", execMode);
        } catch (Throwable ignored) {}
        return o;
    }

    /** 一次 su 调用同时拿到 uid、su 路径、/data/adb 内容与管理器和包名线索。 */
    private static final String ROOT_PROBE_SCRIPT =
            "id -u; echo SEP; command -v su 2>/dev/null; echo SEP; "
            + "ls -1 /data/adb 2>/dev/null; echo SEP; "
            + "command -v ksud 2>/dev/null; command -v apd 2>/dev/null; "
            + "command -v magisk 2>/dev/null; echo SEP; "
            + "pm path me.weishu.kernelsu 2>/dev/null; "
            + "pm path me.bmax.apatch 2>/dev/null; "
            + "pm path com.topjohnwu.magisk 2>/dev/null";

    private void applyRootProbe(String out) {
        String s = out == null ? "" : out;
        String[] seg = s.split("SEP");
        String uid = seg.length > 0 ? seg[0].trim().split("\n")[0].trim() : "";
        boolean ok = uid.equals("0");
        if (seg.length > 1) {
            String b = seg[1].trim().split("\n")[0].trim();
            if (b.length() > 0 && b.indexOf("/") >= 0) rootBinary = b;
        }
        String adb = seg.length > 2 ? seg[2] : "";
        String mgr = "未检测到";
        if (s.indexOf("kernelsu") >= 0 || s.indexOf("ksud") >= 0
                || adb.indexOf("ksu") >= 0) mgr = "KernelSU";
        else if (s.indexOf("apatch") >= 0 || s.indexOf("apd") >= 0
                || adb.indexOf("ap") >= 0) mgr = "APatch";
        else if (s.indexOf("magisk") >= 0 || adb.indexOf("magisk") >= 0) mgr = "Magisk";
        else if (s.indexOf("sui") >= 0) mgr = "Sui";
        if (!"未检测到".equals(mgr)) rootManager = mgr;
        if (ok) {
            rootGranted = true;
            rootUid = "0";
            rootEnabled = true;
        } else {
            rootGranted = false;
            rootUid = "";
        }
    }

    /** 静默确认已授权的 Root：已授权时 su 直接返回，不弹窗；未授权则超时自动放弃。 */
    private boolean silentRootCheck() {
        String out = readProcess(new String[]{"su", "-c", ROOT_PROBE_SCRIPT}, 4500);
        applyRootProbe(out);
        return rootGranted;
    }

    private void probeRootAsync() {
        if (rootProbeDone) return;
        rootProbeDone = true;
        new Thread(new Runnable() {
            public void run() {
                boolean ok = false;
                try { ok = silentRootCheck(); } catch (Throwable ignored) {}
                if (ok) {
                    rootGranted = true;
                    rootUid = "0";
                    rootEnabled = true;
                }
                pushState();
            }
        }).start();
    }

    /** 手动刷新：重新确认授权状态并回调页面。 */
    @android.webkit.JavascriptInterface
    public void rootProbe(final String id) {
        new Thread(new Runnable() {
            public void run() {
                boolean ok = false;
                try { ok = silentRootCheck(); } catch (Throwable ignored) {}
                JSONObject o = rootScanJson();
                try { o.put("fresh", true).put("probed", true); }
                catch (Throwable ignored) {}
                js("window.__onRoot&&window.__onRoot(" + q(id) + "," + o.toString() + ")");
                pushState();
            }
        }).start();
    }

    /** 真正申请 Root 授权：会触发 Magisk / KernelSU 的授权弹窗。 */
    @android.webkit.JavascriptInterface
    public void requestRoot(final String id) {
        new Thread(new Runnable() {
            public void run() {
                String out = readProcess(new String[]{"su", "-c", ROOT_PROBE_SCRIPT}, 6000);
                applyRootProbe(out);
                JSONObject o = rootScanJson();
                try { o.put("detail", out).put("fresh", true); }
                catch (Throwable ignored) {}
                js("window.__onRoot&&window.__onRoot(" + q(id) + "," + o.toString() + ")");
                pushState();
            }
        }).start();
    }

    private boolean rootReady() { return rootEnabled && rootGranted; }

    private String pickMode() {
        if (execMode == 1) return privActive() ? "shizuku" : "app";
        if (execMode == 2) return rootReady() ? "root" : "app";
        if (execMode == 3) return "app";
        if (privActive()) return "shizuku";
        if (rootReady()) return "root";
        return "app";
    }

    private void addItem(org.json.JSONArray a, String g, String k, String v,
                         boolean ok, int lv, String note) {
        try {
            JSONObject o = new JSONObject();
            o.put("g", g).put("k", k).put("v", v).put("ok", ok).put("lv", lv).put("note", note);
            a.put(o);
        } catch (Throwable ignored) {}
    }

    /** 环境检测：系统 / Root / 框架 / 权限 / 能力，一次采集并给出评分。 */
    @android.webkit.JavascriptInterface
    public void envCheck(final String id) {
        new Thread(new Runnable() {
            public void run() {
                org.json.JSONArray items = new org.json.JSONArray();
                JSONObject out = new JSONObject();
                try {
                    // --- 系统基础 ---
                    addItem(items, "系统基础", "Android 版本",
                            Build.VERSION.RELEASE + " · SDK " + Build.VERSION.SDK_INT, true, 0, "");
                    String patch = "";
                    try { patch = Build.VERSION.SECURITY_PATCH; } catch (Throwable ignored) {}
                    addItem(items, "系统基础", "安全补丁", patch.length() > 0 ? patch : "未知",
                            patch.length() > 0, patch.length() > 0 ? 0 : 1, "");
                    addItem(items, "系统基础", "构建类型", Build.TYPE, true,
                            "userdebug".equals(Build.TYPE) || "eng".equals(Build.TYPE) ? 1 : 0, "");
                    boolean releaseKeys = (Build.TAGS != null && Build.TAGS.indexOf("release-keys") >= 0);
                    addItem(items, "系统基础", "系统签名",
                            releaseKeys ? "release-keys（官方签名）" : (Build.TAGS == null ? "未知" : Build.TAGS),
                            releaseKeys, releaseKeys ? 0 : 1, "非 release-keys 可能是测试或自定义系统");

                    String probe = runShell("getenforce; echo SEP; getprop ro.boot.verifiedbootstate; echo SEP; "
                            + "getprop ro.crypto.state; echo SEP; getprop ro.debuggable; echo SEP; "
                            + "getprop ro.secure; echo SEP; getprop sys.usb.config; echo SEP; "
                            + "getprop ro.boot.flash.locked", "app").out;
                    String[] seg = probe.split("SEP");
                    String selinux = seg.length > 0 ? seg[0].trim().split("\n")[0].trim() : "未知";
                    String verified = seg.length > 1 ? seg[1].trim().split("\n")[0].trim() : "";
                    String crypto = seg.length > 2 ? seg[2].trim().split("\n")[0].trim() : "";
                    String debuggable = seg.length > 3 ? seg[3].trim().split("\n")[0].trim() : "";
                    String secure = seg.length > 4 ? seg[4].trim().split("\n")[0].trim() : "";
                    String usbcfg = seg.length > 5 ? seg[5].trim().split("\n")[0].trim() : "";
                    String flashLocked = seg.length > 6 ? seg[6].trim().split("\n")[0].trim() : "";

                    addItem(items, "系统基础", "SELinux",
                            selinux.length() > 0 ? selinux : "未知",
                            "Enforcing".equalsIgnoreCase(selinux),
                            "Permissive".equalsIgnoreCase(selinux) ? 2 : 0,
                            "Permissive 会显著降低系统防护");
                    addItem(items, "系统基础", "验证启动",
                            verified.length() > 0 ? verified : "未知",
                            "green".equalsIgnoreCase(verified),
                            ("orange".equalsIgnoreCase(verified) || "red".equalsIgnoreCase(verified)) ? 2 : 0,
                            "orange/red 通常表示解锁或校验失败");
                    addItem(items, "系统基础", "数据加密",
                            crypto.length() > 0 ? crypto : "未知",
                            "encrypted".equalsIgnoreCase(crypto), 0, "");
                    addItem(items, "系统基础", "Bootloader 锁",
                            flashLocked.length() > 0 ? flashLocked : "未知",
                            "1".equals(flashLocked), "0".equals(flashLocked) ? 1 : 0, "");

                    // --- 开关与安全 ---
                    int adb = 0, dev = 0, nonMarket = 0, a11y = 0;
                    try { adb = android.provider.Settings.Global.getInt(getContentResolver(),
                            android.provider.Settings.Global.ADB_ENABLED, 0); } catch (Throwable ignored) {}
                    try { dev = android.provider.Settings.Global.getInt(getContentResolver(),
                            android.provider.Settings.Global.DEVELOPMENT_SETTINGS_ENABLED, 0); } catch (Throwable ignored) {}
                    try { nonMarket = android.provider.Settings.Secure.getInt(getContentResolver(),
                            android.provider.Settings.Secure.INSTALL_NON_MARKET_APPS, 0); } catch (Throwable ignored) {}
                    try { a11y = android.provider.Settings.Secure.getInt(getContentResolver(),
                            android.provider.Settings.Secure.ACCESSIBILITY_ENABLED, 0); } catch (Throwable ignored) {}
                    boolean usbAdb = usbcfg.indexOf("adb") >= 0;
                    addItem(items, "开关与安全", "开发者选项", dev == 1 ? "已开启" : "未开启",
                            dev != 1, dev == 1 ? 1 : 0, "不用时建议关闭");
                    addItem(items, "开关与安全", "USB 调试",
                            (adb == 1 || usbAdb) ? "已开启" : "未开启",
                            adb != 1 && !usbAdb, (adb == 1 || usbAdb) ? 1 : 0,
                            "连接电脑时可被 ADB 访问");
                    addItem(items, "开关与安全", "未知来源安装", nonMarket == 1 ? "允许" : "禁止",
                            nonMarket != 1, nonMarket == 1 ? 2 : 0, "允许后侧载应用风险升高");
                    addItem(items, "开关与安全", "ro.debuggable",
                            debuggable.length() > 0 ? debuggable : "0",
                            !"1".equals(debuggable), "1".equals(debuggable) ? 2 : 0, "");
                    addItem(items, "开关与安全", "ro.secure",
                            secure.length() > 0 ? secure : "1",
                            "1".equals(secure), "0".equals(secure) ? 2 : 0, "");
                    boolean lock = false;
                    try {
                        android.app.KeyguardManager km = (android.app.KeyguardManager)
                                getSystemService(Context.KEYGUARD_SERVICE);
                        lock = km != null && km.isDeviceSecure();
                    } catch (Throwable ignored) {}
                    addItem(items, "开关与安全", "锁屏密码", lock ? "已设置" : "未设置",
                            lock, lock ? 0 : 2, "无锁屏时设备丢失风险高");
                    int admins = 0;
                    try {
                        android.app.admin.DevicePolicyManager dpm = (android.app.admin.DevicePolicyManager)
                                getSystemService(Context.DEVICE_POLICY_SERVICE);
                        if (dpm != null && dpm.getActiveAdmins() != null) admins = dpm.getActiveAdmins().size();
                    } catch (Throwable ignored) {}
                    addItem(items, "开关与安全", "设备管理器", admins + " 个激活",
                            admins == 0, admins > 0 ? 1 : 0, "留意不认识的激活应用");
                    addItem(items, "开关与安全", "无障碍服务", a11y == 1 ? "已启用" : "未启用",
                            a11y != 1, a11y == 1 ? 1 : 0, "无障碍权限敏感，注意来源");
                    boolean canWrite = false;
                    try { canWrite = android.provider.Settings.System.canWrite(MainActivity.this); }
                    catch (Throwable ignored) {}
                    addItem(items, "开关与安全", "修改系统设置", canWrite ? "已授予" : "未授予",
                            true, canWrite ? 1 : 0, "");

                    // --- Root 环境 ---
                    JSONObject rs = rootScanJson();
                    boolean suFound = rs.optBoolean("installed", false);
                    addItem(items, "Root 环境", "su 二进制",
                            suFound ? rootBinary : "未找到", true, suFound ? 1 : 0, "");
                    addItem(items, "Root 环境", "Root 管理器", rootManager, true,
                            "未检测到".equals(rootManager) ? 0 : 1, "");
                    addItem(items, "Root 环境", "Root 授权",
                            rootGranted ? ("已授权 · uid " + rootUid) : "未授权 / 未申请",
                            true, rootGranted ? 1 : 0, "在 Root 页点「申请授权」触发管理器弹窗");
                    addItem(items, "Root 环境", "Magisk 目录",
                            hasPath(new String[]{"/data/adb/magisk"}) ? "存在" : "不存在",
                            true, hasPath(new String[]{"/data/adb/magisk"}) ? 1 : 0, "");
                    addItem(items, "Root 环境", "KernelSU / APatch",
                            (hasPath(new String[]{"/data/adb/ksu"}) ? "KSU " : "")
                            + (hasPath(new String[]{"/data/adb/ap"}) ? "APatch" : "无"),
                            true, 0, "");
                    String toolbox = readProcess(new String[]{"sh", "-c",
                            "command -v busybox; command -v toybox"}, 2000);
                    addItem(items, "Root 环境", "BusyBox / Toybox",
                            toolbox.length() > 0 ? toolbox.replace("\n", " / ") : "未找到", true, 0, "");

                    // --- 框架与模块 ---
                    boolean shizukuInstalled = pkgInstalled("moe.shizuku.privileged.api");
                    boolean sui = pkgInstalled("me.weishu.sui")
                            || hasPath(new String[]{"/system/xbin/sui", "/data/adb/sui"});
                    boolean xposed = hasPath(new String[]{"/system/framework/XposedBridge.jar"});
                    boolean lsp = pkgInstalled("org.lsposed.manager");
                    boolean riru = hasPath(new String[]{"/data/adb/riru", "/system/lib64/libriru.so"});
                    boolean zygisk = hasPath(new String[]{"/data/adb/magisk/zygisk"});
                    addItem(items, "框架与模块", "Shizuku",
                            shizukuInstalled ? "已安装" : "未安装", true,
                            shizukuInstalled ? 1 : 0, "");
                    addItem(items, "框架与模块", "Shizuku 授权",
                            privActive() ? "已授权且启用" : "未授权 / 已停用", true,
                            privActive() ? 1 : 0, "");
                    addItem(items, "框架与模块", "Sui", sui ? "检测到" : "未检测到",
                            true, sui ? 1 : 0, "");
                    addItem(items, "框架与模块", "Xposed Bridge", xposed ? "存在" : "未检测到",
                            true, xposed ? 1 : 0, "");
                    addItem(items, "框架与模块", "LSPosed", lsp ? "已安装" : "未检测到",
                            true, lsp ? 1 : 0, "");
                    addItem(items, "框架与模块", "Riru / Zygisk",
                            (riru ? "Riru " : "") + (zygisk ? "Zygisk" : (riru ? "" : "无")),
                            true, (riru || zygisk) ? 1 : 0, "");

                    // --- 权限状态 ---
                    String[] perms = {
                        "android.permission.READ_EXTERNAL_STORAGE",
                        "android.permission.WRITE_EXTERNAL_STORAGE",
                        "android.permission.READ_PHONE_STATE",
                        "android.permission.ACCESS_COARSE_LOCATION",
                        "android.permission.POST_NOTIFICATIONS",
                        "android.permission.VIBRATE"
                    };
                    String[] labels = {"读取存储", "写入存储", "电话状态", "粗略定位", "通知", "振动"};
                    for (int i = 0; i < perms.length; i++) {
                        boolean g = false;
                        try { g = checkSelfPermission(perms[i]) == PackageManager.PERMISSION_GRANTED; }
                        catch (Throwable ignored) {}
                        addItem(items, "权限状态", labels[i], g ? "已授予" : "未授予", g, g ? 0 : 1, "");
                    }
                    boolean usage = false;
                    try {
                        android.app.AppOpsManager ops = (android.app.AppOpsManager)
                                getSystemService(Context.APP_OPS_SERVICE);
                        if (ops != null) usage = ops.checkOpNoThrow(
                                "android:get_usage_stats", android.os.Process.myUid(), getPackageName())
                                == android.app.AppOpsManager.MODE_ALLOWED;
                    } catch (Throwable ignored) {}
                    addItem(items, "权限状态", "使用情况访问", usage ? "已授予" : "未授予",
                            usage, usage ? 0 : 1, "用于应用使用时长统计");
                    boolean overlay = false;
                    try { overlay = android.provider.Settings.canDrawOverlays(MainActivity.this); }
                    catch (Throwable ignored) {}
                    addItem(items, "权限状态", "悬浮窗", overlay ? "已授予" : "未授予",
                            overlay, overlay ? 1 : 0, "");

                    // --- 运行能力 ---
                    String mode = pickMode();
                    String[] modeNames = {"自动", "Shizuku", "Root", "普通"};
                    addItem(items, "运行能力", "当前执行引擎", modeNames[execMode] + " → " + mode,
                            true, "app".equals(mode) ? 1 : 0, "可在 Root 页切换");
                    addItem(items, "运行能力", "已装应用", String.valueOf(packageCount()), true, 0, "");
                    addItem(items, "运行能力", "传感器", String.valueOf(sensorList().size()) + " 个", true, 0, "");
                    boolean net = false;
                    try {
                        android.net.ConnectivityManager cm = (android.net.ConnectivityManager)
                                getSystemService(Context.CONNECTIVITY_SERVICE);
                        net = cm != null && cm.getActiveNetworkInfo() != null
                                && cm.getActiveNetworkInfo().isConnected();
                    } catch (Throwable ignored) {}
                    addItem(items, "运行能力", "网络连接", net ? "已连接" : "未连接", true, 0, "");

                    int score = 100;
                    for (int i = 0; i < items.length(); i++) {
                        JSONObject it = items.getJSONObject(i);
                        int lv = it.optInt("lv", 0);
                        if (lv == 2) score -= 6;
                        else if (lv == 1) score -= 2;
                        if (!it.optBoolean("ok", true) && lv == 0) score -= 2;
                    }
                    if (score < 0) score = 0;
                    if (score > 100) score = 100;
                    String verdict = score >= 85 ? "环境良好，未发现明显风险"
                            : score >= 65 ? "基本可用，有几项建议留意"
                            : "存在多项风险项，建议逐条检查";
                    out.put("ok", true).put("score", score).put("verdict", verdict)
                        .put("count", items.length()).put("items", items)
                        .put("time", System.currentTimeMillis())
                        .put("mode", mode).put("root", rs);
                } catch (Throwable e) {
                    try { out.put("ok", false).put("err", String.valueOf(e)); }
                    catch (Throwable ignored) {}
                }
                js("window.__onEnv&&window.__onEnv(" + q(id) + "," + out.toString() + ")");
            }
        }).start();
    }

    private Result runShell(String cmd) { return runShell(cmd, null); }

    private Result runShell(String cmd, String forceMode) {
        Result r = new Result();
        Process p = null;
        String mode = forceMode == null ? pickMode() : forceMode;
        if (mode.equals("shizuku")) {
            try {
                Method m = Shizuku.class.getDeclaredMethod("newProcess",
                        String[].class, String[].class, String.class);
                m.setAccessible(true);
                p = (Process) m.invoke(null,
                        new String[]{"sh", "-c", cmd}, null, null);
                r.mode = "shizuku";
            } catch (Throwable t2) {
                r.err = "Shizuku 进程启动失败：" + t2 + "\n尝试其它引擎。\n";
                mode = "app";
            }
        }
        if (p == null && mode.equals("root")) {
            if (!rootGranted) {
                r.err += "尚未确认 Root 授权，请先在「Root 授权」页申请。\n";
                r.mode = "app";
                r.ok = false;
                return r;
            }
            try {
                p = Runtime.getRuntime().exec(new String[]{"su", "-c", cmd});
                r.mode = "root";
            } catch (Throwable t2) {
                r.err += "Root 进程启动失败：" + t2 + "\n尝试普通权限执行。\n";
                mode = "app";
            }
        }
        if (p == null) {
            try {
                p = Runtime.getRuntime().exec(new String[]{"sh", "-c", cmd});
                r.mode = "app";
            } catch (Throwable t2) {
                r.ok = false;
                r.err += "命令启动失败：" + t2;
                return r;
            }
        }

        final StringBuilder so = new StringBuilder();
        final StringBuilder se = new StringBuilder();
        final Process fp = p;
        Thread ro = new Thread(new Runnable() {
            public void run() {
                readInto(fp.getInputStream(), so);
            }
        });
        Thread re = new Thread(new Runnable() {
            public void run() {
                readInto(fp.getErrorStream(), se);
            }
        });
        final int[] code = new int[]{-1};
        Thread waiter = new Thread(new Runnable() {
            public void run() {
                try {
                    code[0] = fp.waitFor();
                } catch (Throwable ignored) {
                }
            }
        });
        ro.start();
        re.start();
        waiter.start();
        try {
            waiter.join(8000);
        } catch (InterruptedException ignored) {
        }
        if (waiter.isAlive()) {
            try {
                fp.destroy();
            } catch (Throwable ignored) {
            }
            se.append("\n[执行超时，已终止进程]\n");
        }
        try {
            ro.join(1500);
            re.join(1500);
        } catch (InterruptedException ignored) {
        }
        r.code = code[0];
        r.out = so.toString();
        r.err += se.toString();
        r.ok = (r.code == 0) || r.out.length() > 0;
        return r;
    }

    private static void readInto(InputStream in, StringBuilder sb) {
        if (in == null) {
            return;
        }
        try {
            BufferedReader br = new BufferedReader(new InputStreamReader(in, "UTF-8"));
            char[] buf = new char[2048];
            int n;
            while ((n = br.read(buf)) > 0 && sb.length() < MAX_OUT) {
                sb.append(buf, 0, n);
            }
            br.close();
        } catch (Throwable ignored) {
        }
    }

    // ---------- JSON 数据 ----------

    private String stateJson() {
        StringBuilder b = new StringBuilder("{");
        b.append("\"ok\":true,");
        b.append("\"privEnabled\":").append(privEnabled()).append(",");
        b.append("\"shizuku\":").append(shizukuJson()).append(",");
        b.append("\"device\":").append(deviceJson()).append(",");
        b.append("\"battery\":").append(batteryJson()).append(",");
        b.append("\"mem\":").append(memJson()).append(",");
        b.append("\"appCount\":").append(packageCount()).append(",");
        b.append("\"sensorCount\":").append(sensorList().size()).append(",");
        b.append("\"execMode\":").append(execMode).append(",");
        b.append("\"root\":").append(rootScanJson().toString());
        return b.append("}").toString();
    }

    private int packageCount() {
        try {
            return getPackageManager().getInstalledPackages(0).size();
        } catch (Throwable t) {
            return 0;
        }
    }

    private List<Sensor> sensorList() {
        try {
            SensorManager sm = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
            return sm.getSensorList(Sensor.TYPE_ALL);
        } catch (Throwable t) {
            return new ArrayList<Sensor>();
        }
    }

    private String deviceJson() {
        DisplayMetrics dm = getResources().getDisplayMetrics();
        long[] st = storage();
        StringBuilder b = new StringBuilder("{");
        b.append("\"brand\":").append(q(Build.BRAND)).append(",");
        b.append("\"model\":").append(q(Build.MODEL)).append(",");
        b.append("\"manufacturer\":").append(q(Build.MANUFACTURER)).append(",");
        b.append("\"product\":").append(q(Build.PRODUCT)).append(",");
        b.append("\"device\":").append(q(Build.DEVICE)).append(",");
        b.append("\"board\":").append(q(Build.BOARD)).append(",");
        b.append("\"hardware\":").append(q(Build.HARDWARE)).append(",");
        b.append("\"fingerprint\":").append(q(Build.FINGERPRINT)).append(",");
        b.append("\"bootloader\":").append(q(Build.BOOTLOADER)).append(",");
        b.append("\"android\":").append(q(Build.VERSION.RELEASE)).append(",");
        b.append("\"sdk\":").append(Build.VERSION.SDK_INT).append(",");
        b.append("\"securityPatch\":").append(q(Build.VERSION.SDK_INT >= 23 ? Build.VERSION.SECURITY_PATCH : "")).append(",");
        b.append("\"abi\":").append(q(Build.CPU_ABI)).append(",");
        b.append("\"cores\":").append(Runtime.getRuntime().availableProcessors()).append(",");
        b.append("\"width\":").append(dm.widthPixels).append(",");
        b.append("\"height\":").append(dm.heightPixels).append(",");
        b.append("\"density\":").append(dm.density).append(",");
        b.append("\"dpi\":").append(dm.densityDpi).append(",");
        b.append("\"uptime\":").append(SystemClock.uptimeMillis()).append(",");
        b.append("\"memTotal\":").append(memKb("MemTotal:") * 1024L).append(",");
        b.append("\"memAvail\":").append(memKb("MemAvailable:") * 1024L).append(",");
        b.append("\"storageTotal\":").append(st[0]).append(",");
        b.append("\"storageAvail\":").append(st[1]).append(",");
        b.append("\"cpuinfo\":").append(q(readProc("/proc/cpuinfo", 60))).append(",");
        b.append("\"curFreq\":").append(q(readFirstLine("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"))).append(",");
        b.append("\"maxFreq\":").append(q(readFirstLine("/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq"))).append(",");
        // —— 新增：屏幕 / 区域 / 内核 ——
        float refresh = 0f;
        String rates = "";
        int rotation = 0;
        try {
            Display ds = getWindowManager().getDefaultDisplay();
            refresh = ds.getRefreshRate();
            float[] rr = ds.getSupportedRefreshRates();
            StringBuilder rb = new StringBuilder();
            for (int i = 0; i < rr.length; i++) {
                if (i > 0) rb.append(" / ");
                rb.append(String.format(Locale.US, "%.0f", rr[i])).append("Hz");
            }
            rates = rb.toString();
            rotation = ds.getRotation();
        } catch (Throwable ignored) {
        }
        Configuration cfg = getResources().getConfiguration();
        double inch = 0;
        try {
            double w = dm.widthPixels / dm.xdpi, h = dm.heightPixels / dm.ydpi;
            inch = Math.sqrt(w * w + h * h);
        } catch (Throwable ignored) {
        }
        if (Double.isNaN(inch) || Double.isInfinite(inch)) inch = 0;
        int statusH = 0, navH = 0;
        try {
            statusH = getResources().getDimensionPixelSize(
                    getResources().getIdentifier("status_bar_height", "dimen", "android"));
            navH = getResources().getDimensionPixelSize(
                    getResources().getIdentifier("navigation_bar_height", "dimen", "android"));
        } catch (Throwable ignored) {
        }
        b.append("\"refresh\":").append(String.format(Locale.US, "%.1f", refresh)).append(",");
        b.append("\"refreshRates\":").append(q(rates)).append(",");
        b.append("\"rotation\":").append(rotation).append(",");
        b.append("\"smallestWidth\":").append(cfg.smallestScreenWidthDp).append(",");
        b.append("\"fontScale\":").append(cfg.fontScale).append(",");
        b.append("\"nightMode\":").append((cfg.uiMode & Configuration.UI_MODE_NIGHT_MASK)).append(",");
        b.append("\"screenInch\":").append(String.format(Locale.US, "%.2f", inch)).append(",");
        b.append("\"statusBar\":").append(statusH).append(",");
        b.append("\"navBar\":").append(navH).append(",");
        b.append("\"language\":").append(q(Locale.getDefault().getDisplayName() + " (" + Locale.getDefault() + ")")).append(",");
        b.append("\"timezone\":").append(q(TimeZone.getDefault().getID())).append(",");
        b.append("\"kernel\":").append(q(System.getProperty("os.version", "—"))).append(",");
        b.append("\"vm\":").append(q(System.getProperty("java.vm.version", "—"))).append(",");
        b.append("\"bootTime\":").append(System.currentTimeMillis() - SystemClock.elapsedRealtime());
        return b.append("}").toString();
    }

    private String batteryJson() {
        Intent i = registerReceiver(null,
                new android.content.IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int level = i != null ? i.getIntExtra("level", -1) : -1;
        int scale = i != null ? i.getIntExtra("scale", 100) : 100;
        int status = i != null ? i.getIntExtra("status", -1) : -1;
        int plugged = i != null ? i.getIntExtra("plugged", 0) : 0;
        int temp = i != null ? i.getIntExtra("temperature", -1) : -1;
        int volt = i != null ? i.getIntExtra("voltage", -1) : -1;
        int health = i != null ? i.getIntExtra("health", -1) : -1;
        String tech = i != null ? i.getStringExtra("technology") : "";
        StringBuilder b = new StringBuilder("{");
        b.append("\"level\":").append(level).append(",");
        b.append("\"scale\":").append(scale).append(",");
        b.append("\"status\":").append(status).append(",");
        b.append("\"plugged\":").append(plugged).append(",");
        b.append("\"temperature\":").append(temp).append(",");
        b.append("\"voltage\":").append(volt).append(",");
        b.append("\"health\":").append(health).append(",");
        b.append("\"technology\":").append(q(tech)).append(",");
        // —— 新增：实时电流 / 充电计数 / 估算容量 ——
        int current = Integer.MIN_VALUE, counter = Integer.MIN_VALUE, energy = Integer.MIN_VALUE;
        long remain = -1;
        boolean saver = false;
        try {
            BatteryManager bm = (BatteryManager) getSystemService(Context.BATTERY_SERVICE);
            current = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW);
            counter = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER);
            energy = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_ENERGY_COUNTER);
            if (Build.VERSION.SDK_INT >= 28) {
                try {
                    remain = bm.computeChargeTimeRemaining();
                } catch (Throwable ignored) {
                }
            }
            PowerManager pwm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            saver = pwm.isPowerSaveMode();
        } catch (Throwable ignored) {
        }
        double ratio = scale > 0 ? (double) level / scale : 0;
        double designMah = (counter > 0 && ratio > 0.01) ? counter / ratio / 1000.0 : 0;
        double powerW = (current != Integer.MIN_VALUE && volt > 0)
                ? Math.abs((double) current) * volt / 1000000000.0 : 0;
        b.append("\"current\":").append(current == Integer.MIN_VALUE ? -1 : current).append(",");
        b.append("\"chargeCounter\":").append(counter == Integer.MIN_VALUE ? -1 : counter).append(",");
        b.append("\"energyCounter\":").append(energy == Integer.MIN_VALUE ? -1 : energy).append(",");
        b.append("\"designMah\":").append(designMah).append(",");
        b.append("\"powerW\":").append(powerW).append(",");
        b.append("\"remainMs\":").append(remain).append(",");
        b.append("\"saver\":").append(saver);
        return b.append("}").toString();
    }

    private String memJson() {
        long avail = 0, total = 0, threshold = 0;
        boolean low = false;
        try {
            ActivityManager am = (ActivityManager) getSystemService(Context.ACTIVITY_SERVICE);
            ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            avail = mi.availMem;
            threshold = mi.threshold;
            low = mi.lowMemory;
            if (Build.VERSION.SDK_INT >= 16) {
                total = mi.totalMem;
            }
        } catch (Throwable ignored) {
        }
        StringBuilder b = new StringBuilder("{");
        b.append("\"avail\":").append(avail).append(",");
        b.append("\"total\":").append(total).append(",");
        b.append("\"threshold\":").append(threshold).append(",");
        b.append("\"low\":").append(low);
        return b.append("}").toString();
    }

    private String appsJson() {
        PackageManager pm = getPackageManager();
        List<PackageInfo> list;
        try {
            list = pm.getInstalledPackages(0);
        } catch (Throwable t) {
            list = new ArrayList<PackageInfo>();
        }
        List<String[]> items = new ArrayList<String[]>();
        for (int k = 0; k < list.size(); k++) {
            PackageInfo pi = list.get(k);
            String name = pi.packageName;
            try {
                if (pi.applicationInfo != null) {
                    name = String.valueOf(pi.applicationInfo.loadLabel(pm));
                }
            } catch (Throwable ignored) {
            }
            String ver = pi.versionName == null ? "" : pi.versionName;
            int sys = (pi.applicationInfo != null
                    && (pi.applicationInfo.flags & ApplicationInfo.FLAG_SYSTEM) != 0) ? 1 : 0;
            int enabledState = PackageManager.COMPONENT_ENABLED_STATE_DEFAULT;
            try {
                enabledState = pm.getApplicationEnabledSetting(pi.packageName);
            } catch (Throwable ignored) {
            }
            int frozen = (enabledState == PackageManager.COMPONENT_ENABLED_STATE_DISABLED
                    || enabledState == PackageManager.COMPONENT_ENABLED_STATE_DISABLED_USER
                    || enabledState == PackageManager.COMPONENT_ENABLED_STATE_DISABLED_UNTIL_USED) ? 1 : 0;
            items.add(new String[]{name, pi.packageName, ver,
                    String.valueOf(sys), String.valueOf(frozen)});
        }
        Collections.sort(items, new Comparator<String[]>() {
            public int compare(String[] a, String[] b) {
                return a[0].compareToIgnoreCase(b[0]);
            }
        });
        StringBuilder b = new StringBuilder("[");
        for (int k = 0; k < items.size(); k++) {
            String[] it = items.get(k);
            if (k > 0) {
                b.append(",");
            }
            b.append("{\"n\":").append(q(it[0]))
                    .append(",\"p\":").append(q(it[1]))
                    .append(",\"v\":").append(q(it[2]))
                    .append(",\"s\":").append(it[3])
                    .append(",\"e\":").append(it[4]).append("}");
        }
        return b.append("]").toString();
    }

    private String appDetailJson(String pkg) {
        PackageManager pm = getPackageManager();
        try {
            PackageInfo pi = pm.getPackageInfo(pkg, PackageManager.GET_PERMISSIONS);
            ApplicationInfo ai = pi.applicationInfo;
            String apk = ai == null ? "" : ai.sourceDir;
            long size = 0;
            try {
                size = new File(apk).length();
            } catch (Throwable ignored) {
            }
            StringBuilder b = new StringBuilder("{");
            b.append("\"ok\":true,");
            b.append("\"n\":").append(q(String.valueOf(ai == null ? pkg : ai.loadLabel(pm)))).append(",");
            b.append("\"p\":").append(q(pkg)).append(",");
            b.append("\"v\":").append(q(pi.versionName == null ? "" : pi.versionName)).append(",");
            b.append("\"vc\":").append(pi.versionCode).append(",");
            b.append("\"target\":").append(ai == null ? 0 : ai.targetSdkVersion).append(",");
            b.append("\"minSdk\":").append(ai == null ? 0 : ai.minSdkVersion).append(",");
            b.append("\"first\":").append(pi.firstInstallTime).append(",");
            b.append("\"last\":").append(pi.lastUpdateTime).append(",");
            b.append("\"apk\":").append(q(apk)).append(",");
            b.append("\"size\":").append(size).append(",");
            b.append("\"enabled\":").append(ai != null && ai.enabled).append(",");
            b.append("\"sys\":").append(ai != null && (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0).append(",");
            b.append("\"launchable\":").append(pm.getLaunchIntentForPackage(pkg) != null).append(",");
            b.append("\"perms\":[");
            String[] ps = pi.requestedPermissions;
            if (ps != null) {
                for (int i = 0; i < ps.length; i++) {
                    if (i > 0) {
                        b.append(",");
                    }
                    b.append(q(ps[i]));
                }
            }
            b.append("]}");
            return b.toString();
        } catch (Throwable t) {
            return "{\"ok\":false,\"err\":" + q(String.valueOf(t)) + "}";
        }
    }

    private String sensorsJson() {
        List<Sensor> list = sensorList();
        StringBuilder b = new StringBuilder("[");
        for (int i = 0; i < list.size(); i++) {
            Sensor s = list.get(i);
            if (i > 0) {
                b.append(",");
            }
            b.append("{\"n\":").append(q(s.getName()))
                    .append(",\"v\":").append(q(s.getVendor()))
                    .append(",\"t\":").append(s.getType())
                    .append(",\"r\":").append(s.getResolution())
                    .append(",\"m\":").append(s.getMaximumRange())
                    .append(",\"p\":").append(s.getPower()).append("}");
        }
        return b.append("]").toString();
    }

    // ---------- helpers ----------

    private static String q(String s) {
        if (s == null) {
            return "\"\"";
        }
        StringBuilder b = new StringBuilder("\"");
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '"') {
                b.append("\\\"");
            } else if (c == '\\') {
                b.append("\\\\");
            } else if (c == '\n') {
                b.append("\\n");
            } else if (c == '\r') {
                b.append("\\r");
            } else if (c == '\t') {
                b.append("\\t");
            } else if (c < 0x20 || c > 0x7e) {
                b.append(String.format("\\u%04x", (int) c));
            } else {
                b.append(c);
            }
        }
        return b.append("\"").toString();
    }

    private static long memKb(String key) {
        try {
            BufferedReader r = new BufferedReader(
                    new InputStreamReader(new FileInputStream("/proc/meminfo"), "UTF-8"));
            String s;
            while ((s = r.readLine()) != null) {
                if (s.startsWith(key)) {
                    String[] p = s.trim().split("\\s+");
                    if (p.length >= 2) {
                        r.close();
                        return Long.parseLong(p[1]);
                    }
                }
            }
            r.close();
        } catch (Throwable ignored) {
        }
        return 0L;
    }

    private static long[] storage() {
        try {
            StatFs st = new StatFs(Environment.getDataDirectory().getPath());
            long bs = st.getBlockSize();
            return new long[]{bs * st.getBlockCount(), bs * st.getAvailableBlocks()};
        } catch (Throwable ignored) {
            return new long[]{0L, 0L};
        }
    }

    private static String readFirstLine(String path) {
        try {
            BufferedReader r = new BufferedReader(
                    new InputStreamReader(new FileInputStream(path), "UTF-8"));
            String s = r.readLine();
            r.close();
            return s == null ? "" : s.trim();
        } catch (Throwable ignored) {
            return "";
        }
    }

    private static String readProc(String path, int maxLines) {
        StringBuilder b = new StringBuilder();
        try {
            BufferedReader r = new BufferedReader(
                    new InputStreamReader(new FileInputStream(path), "UTF-8"));
            String s;
            int n = 0;
            while ((s = r.readLine()) != null && n < maxLines) {
                b.append(s).append("\n");
                n++;
            }
            r.close();
        } catch (Throwable ignored) {
        }
        return b.toString();
    }
    /** 接收控制台 App 的端口变更广播（显式广播，跨 App 可用）。 */
    public static class PortReceiver extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            try {
                int p = i.getIntExtra("port", 0);
                if (p >= 1024 && p <= 65535) {
                    c.getSharedPreferences("tb_runtime", MODE_PRIVATE)
                            .edit().putInt("console_port", p).apply();
                }
            } catch (Throwable ignored) {}
        }
    }

}
