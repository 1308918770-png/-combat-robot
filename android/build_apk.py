# -*- coding: utf-8 -*-
"""直接把网页打成安卓 APK（不装 Gradle/Android Studio，只用本机已装的
JDK + Android SDK build-tools：aapt2 / javac / d8 / zipalign / apksigner）。

用法：  python build_apk.py
产物：  F:/格斗机器人装配台/格斗机器人.apk

每次改完 assembly_template_rapier.html → build_rapier.py → 再跑这个脚本，
APK 里的 index.html 就是最新那份页面，手机和电脑共用同一套代码。

注意：aapt2 是原生程序，读不了中文路径（会报 failed to open directory），
所以真正编译放在系统临时目录下的纯英文路径里做，产物再拷回来。
"""
import os, sys, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # 格斗机器人装配台
SDK = os.environ.get('ANDROID_SDK_ROOT') or os.environ.get('ANDROID_HOME') \
      or os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Android', 'Sdk')
BT = os.path.join(SDK, 'build-tools', '36.0.0')
AJ = os.path.join(SDK, 'platforms', 'android-36', 'android.jar')
# 工作目录必须是纯英文（aapt2 读不了中文路径）；放在工程所在的盘根下
WORK = os.path.splitdrive(ROOT)[0] + os.sep + 'wb_arena_build'
APK = os.path.join(ROOT, '格斗机器人.apk')
KS = os.path.join(HERE, 'wb.keystore')            # 签名密钥留在工程里，升级能覆盖安装
KSPASS = 'wbarena'
ALIAS = 'wb'


def run(cmd, cwd=WORK, shell_bat=False):
    print('  $', os.path.basename(cmd[0]) + ' ...')
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stdout)
        print(p.stderr)
        raise SystemExit('失败: ' + ' '.join(cmd))
    if (p.stdout or '').strip():
        print('    ' + (p.stdout or '').strip().replace('\n', '\n    '))
    return p


def bat(name):
    """build-tools 里的是 .bat，Windows 下要走 cmd /c。"""
    return ['cmd', '/c', os.path.join(BT, name)]


def find_keytool():
    """keytool 不在 PATH 里（只有 java/javac 的 shim），按常见位置找一遍。"""
    cands = []
    if os.environ.get('JAVA_HOME'):
        cands.append(os.path.join(os.environ['JAVA_HOME'], 'bin', 'keytool.exe'))
    for base in (r'C://Program Files\Java', r'C://Program Files (x86)\Java',
                 r'C://Program Files\Eclipse Adoptium', r'C://Program Files\Microsoft'):
        if os.path.isdir(base):
            for d in sorted(os.listdir(base), reverse=True):
                cands.append(os.path.join(base, d, 'bin', 'keytool.exe'))
    w = shutil.which('keytool')
    if w:
        cands.insert(0, w)
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def main():
    for f in (AJ, os.path.join(BT, 'aapt2.exe')):
        if not os.path.exists(f):
            raise SystemExit('缺 SDK 组件: ' + f)

    # 1) 把工程和最新页面搬进英文临时目录
    print('[1/6] 准备临时工作目录')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    shutil.copyfile(os.path.join(HERE, 'AndroidManifest.xml'), os.path.join(WORK, 'AndroidManifest.xml'))
    shutil.copytree(os.path.join(HERE, 'res'), os.path.join(WORK, 'res'))
    shutil.copytree(os.path.join(HERE, 'java'), os.path.join(WORK, 'java'))
    assets = os.path.join(WORK, 'assets')
    os.makedirs(os.path.join(assets, 'vendor'))
    shutil.copyfile(os.path.join(ROOT, 'assembly_rapier.html'), os.path.join(assets, 'index.html'))
    shutil.copyfile(os.path.join(ROOT, 'vendor', 'rapier.iife.js'),
                    os.path.join(assets, 'vendor', 'rapier.iife.js'))
    print('    index.html %.1f MB, rapier %.1f MB' % (
        os.path.getsize(os.path.join(assets, 'index.html')) / 1e6,
        os.path.getsize(os.path.join(assets, 'vendor', 'rapier.iife.js')) / 1e6))

    for d in ('out_res', 'out_classes', 'out_dex'):
        os.makedirs(os.path.join(WORK, d), exist_ok=True)

    # 2) 编译资源
    print('[2/6] aapt2 compile')
    reszip = os.path.join(WORK, 'res.zip')
    run([os.path.join(BT, 'aapt2.exe'), 'compile', '--dir', os.path.join(WORK, 'res'), '-o', reszip])

    # 3) 链接成未签名 APK（含 assets）
    print('[3/6] aapt2 link')
    base = os.path.join(WORK, 'base.apk')
    run([os.path.join(BT, 'aapt2.exe'), 'link', '-o', base,
         '-I', AJ,
         '--manifest', os.path.join(WORK, 'AndroidManifest.xml'),
         '--min-sdk-version', '21', '--target-sdk-version', '34',
         '-A', assets, reszip])

    # 4) Java → class → dex
    print('[4/6] javac + d8')
    java_src = os.path.join(WORK, 'java', 'cn', 'wb', 'arena', 'MainActivity.java')
    run(['javac', '-encoding', 'UTF-8', '-source', '8', '-target', '8',
         '-classpath', AJ, '-d', os.path.join(WORK, 'out_classes'), java_src])
    classes = []
    for r, _d, fs in os.walk(os.path.join(WORK, 'out_classes')):
        for f in fs:
            if f.endswith('.class'):
                classes.append(os.path.join(r, f))
    run(['cmd', '/c', os.path.join(BT, 'd8.bat'), '--lib', AJ, '--min-api', '21',
         '--output', os.path.join(WORK, 'out_dex')] + classes)

    # 5) 把 classes.dex 塞进 APK，再对齐
    print('[5/6] 打包 dex + zipalign')
    unsigned = os.path.join(WORK, 'unsigned.apk')
    shutil.copyfile(base, unsigned)
    with zipfile.ZipFile(unsigned, 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(WORK, 'out_dex', 'classes.dex'), 'classes.dex')
    aligned = os.path.join(WORK, 'aligned.apk')
    run([os.path.join(BT, 'zipalign.exe'), '-f', '4', unsigned, aligned])

    # 6) 签名
    if not os.path.exists(KS):
        print('[6/6] 生成签名密钥（只做一次，以后升级都用它）')
        keytool = find_keytool()
        if not keytool:
            raise SystemExit('找不到 keytool：设 JAVA_HOME 或装一个 JDK')
        run([keytool, '-genkeypair', '-keystore', KS, '-alias', ALIAS,
             '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
             '-storepass', KSPASS, '-keypass', KSPASS,
             '-dname', 'CN=Robot Arena, OU=WB, O=WB, L=NA, S=NA, C=CN'])
    print('[6/6] apksigner 签名')
    signed = os.path.join(WORK, 'signed.apk')
    run(['cmd', '/c', os.path.join(BT, 'apksigner.bat'), 'sign',
         '--ks', KS, '--ks-key-alias', ALIAS,
         '--ks-pass', 'pass:' + KSPASS, '--key-pass', 'pass:' + KSPASS,
         '--out', signed, aligned])

    # 产物拷回工程目录（中文路径交给 python 处理，别让 apksigner 直接写）
    if os.path.exists(APK):
        os.remove(APK)
    shutil.copyfile(signed, APK)
    print('\nOK -> %s  (%.1f MB)' % (APK, os.path.getsize(APK) / 1e6))
    run(['cmd', '/c', os.path.join(BT, 'apksigner.bat'), 'verify', '--verbose', APK])


if __name__ == '__main__':
    main()
