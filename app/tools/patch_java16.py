#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.6 Java：命令执行改固定线程池（减少 7 段并发时的线程创建与 Root 管理器压力），
缩短 shell 等待超时，避免某段卡住拖慢整轮采集。"""
P = "src/com/yuanbao/scenelite/MainActivity.java"
t = open(P, encoding="utf-8").read()

def rep(a, b, must=True):
    global t
    if must and a not in t:
        raise SystemExit("ANCHOR: " + a[:170].replace("\n", " "))
    t = t.replace(a, b, 1)

# import
rep("import java.io.InputStream;", "import java.io.InputStream;\nimport java.util.concurrent.ExecutorService;\nimport java.util.concurrent.Executors;")

# 字段
anchor = "    private class Bridge {"
rep(anchor, """    /** v1.6：固定线程池执行 shell 命令，避免每轮采集反复创建线程。 */
    private final ExecutorService shellPool = Executors.newFixedThreadPool(4);

""" + anchor)

rep("""            new Thread(new Runnable() {
                public void run() {
                    String fm = (mode == null || mode.length() == 0 || mode.equals("auto"))
                            ? null : mode;
                    Result r = runShell(cmd, fm);
                    String payload = "{\\"ok\\":" + r.ok + ",\\"mode\\":" + q(r.mode)
                            + ",\\"cmd\\":" + q(cmd) + ",\\"out\\":" + q(r.out)
                            + ",\\"err\\":" + q(r.err) + ",\\"code\\":" + r.code + "}";
                    js("window.__onExec&&window.__onExec(" + q(id) + "," + payload + ")");
                }
            }).start();""",
"""            shellPool.execute(new Runnable() {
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
                    final String payload = "{\\"ok\\":" + r.ok + ",\\"mode\\":" + q(r.mode)
                            + ",\\"cmd\\":" + q(cmd) + ",\\"out\\":" + q(r.out)
                            + ",\\"err\\":" + q(r.err) + ",\\"code\\":" + r.code + "}";
                    final String fid = id;
                    js("window.__onExec&&window.__onExec(" + q(fid) + "," + payload + ")");
                }
            });""")

# 缩短超时
rep("            waiter.join(15000);", "            waiter.join(8000);")

open(P, "w", encoding="utf-8").write(t)
print("JAVA16 | pool:", "shellPool" in t, "| timeout 8s:", "waiter.join(8000);" in t,
      "| no new Thread in execAs:", "}).start();" not in t[t.find('public void execAs'):t.find('public void execAs')+900])
