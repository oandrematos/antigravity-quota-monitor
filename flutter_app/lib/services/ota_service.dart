import 'dart:convert';
import 'dart:io';
import 'package:cryptography/cryptography.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class AppReleaseMeta {
  final String version;
  final int versionCode;
  final String releaseId;
  final String abi;
  final int size;
  final String sha256;
  final int chunks;
  final int chunkSize;
  final String notes;
  final String publishedAt;

  const AppReleaseMeta({
    required this.version,
    required this.versionCode,
    required this.releaseId,
    required this.abi,
    required this.size,
    required this.sha256,
    required this.chunks,
    required this.chunkSize,
    required this.notes,
    required this.publishedAt,
  });

  factory AppReleaseMeta.fromJson(Map<String, dynamic> json) {
    return AppReleaseMeta(
      version: (json['version'] ?? '').toString(),
      versionCode: (json['version_code'] is num) ? (json['version_code'] as num).toInt() : 0,
      releaseId: (json['release_id'] ?? '').toString(),
      abi: (json['abi'] ?? 'universal').toString(),
      size: (json['size'] is num) ? (json['size'] as num).toInt() : 0,
      sha256: (json['sha256'] ?? '').toString().toLowerCase(),
      chunks: (json['chunks'] is num) ? (json['chunks'] as num).toInt() : 0,
      chunkSize: (json['chunk_size'] is num) ? (json['chunk_size'] as num).toInt() : 0,
      notes: (json['notes'] ?? '').toString(),
      publishedAt: (json['published_at'] ?? '').toString(),
    );
  }

  Map<String, dynamic> toJson() => {
        'version': version,
        'version_code': versionCode,
        'release_id': releaseId,
        'abi': abi,
        'size': size,
        'sha256': sha256,
        'chunks': chunks,
        'chunk_size': chunkSize,
        'notes': notes,
        'published_at': publishedAt,
      };
}

class InstalledAppInfo {
  final String versionName;
  final int versionCode;
  final String cacheDir;
  final bool canInstallPackages;

  const InstalledAppInfo({
    required this.versionName,
    required this.versionCode,
    required this.cacheDir,
    required this.canInstallPackages,
  });
}

class OtaCheckResult {
  final InstalledAppInfo installed;
  final AppReleaseMeta? latest;
  final bool hasUpdate;
  final bool skipped;

  const OtaCheckResult({
    required this.installed,
    this.latest,
    required this.hasUpdate,
    this.skipped = false,
  });
}

class OtaService {
  static const _channel = MethodChannel('org.nexus.ag_quota_monitor/ota');
  static const _kLastCheckMs = 'ota_last_check_ms';
  static const _kCachedMeta = 'ota_cached_meta_json';
  static const _kCachedEtag = 'ota_cached_etag';
  static const _kAutoCheckCooldownMs = 3600 * 1000; // 1h

  static bool get isAndroid => Platform.isAndroid;

  static Future<InstalledAppInfo> getInstalledInfo() async {
    if (!isAndroid) {
      return const InstalledAppInfo(
        versionName: 'desktop',
        versionCode: 0,
        cacheDir: '',
        canInstallPackages: false,
      );
    }
    final map = await _channel.invokeMapMethod<String, dynamic>('getAppInfo');
    return InstalledAppInfo(
      versionName: (map?['versionName'] ?? '0.0.0').toString(),
      versionCode: (map?['versionCode'] is num) ? (map!['versionCode'] as num).toInt() : 0,
      cacheDir: (map?['cacheDir'] ?? '').toString(),
      canInstallPackages: map?['canInstallPackages'] == true,
    );
  }

  static Future<void> openInstallSettings() async {
    if (!isAndroid) return;
    await _channel.invokeMethod<void>('openInstallSettings');
  }

  static Future<OtaCheckResult> checkForUpdate(
    String baseUrl,
    String readToken, {
    bool force = false,
  }) async {
    final installed = await getInstalledInfo();
    final clean = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    if (!isAndroid || clean.isEmpty) {
      return OtaCheckResult(installed: installed, hasUpdate: false, skipped: true);
    }

    final prefs = await SharedPreferences.getInstance();
    final nowMs = DateTime.now().millisecondsSinceEpoch;
    final lastCheck = prefs.getInt(_kLastCheckMs) ?? 0;

    AppReleaseMeta? cachedMeta;
    final rawCached = prefs.getString(_kCachedMeta);
    if (rawCached != null && rawCached.isNotEmpty) {
      try {
        cachedMeta = AppReleaseMeta.fromJson(jsonDecode(rawCached) as Map<String, dynamic>);
      } catch (_) {}
    }

    if (!force && (nowMs - lastCheck) < _kAutoCheckCooldownMs) {
      return OtaCheckResult(
        installed: installed,
        latest: cachedMeta,
        hasUpdate: cachedMeta != null && cachedMeta.versionCode > installed.versionCode,
        skipped: true,
      );
    }

    final etag = force ? null : prefs.getString(_kCachedEtag);
    final resp = await http.get(
      Uri.parse('$clean/v1/app/latest'),
      headers: {
        'Accept': 'application/json',
        if (readToken.trim().isNotEmpty) 'Authorization': 'Bearer ${readToken.trim()}',
        if (etag != null && etag.isNotEmpty) 'If-None-Match': etag,
      },
    ).timeout(const Duration(seconds: 15));

    await prefs.setInt(_kLastCheckMs, nowMs);

    if (resp.statusCode == 304) {
      return OtaCheckResult(
        installed: installed,
        latest: cachedMeta,
        hasUpdate: cachedMeta != null && cachedMeta.versionCode > installed.versionCode,
      );
    }
    if (resp.statusCode == 404) {
      return OtaCheckResult(installed: installed, latest: null, hasUpdate: false);
    }
    if (resp.statusCode != 200) {
      throw Exception('HTTP ${resp.statusCode} ao consultar atualizacao OTA.');
    }

    final meta = AppReleaseMeta.fromJson(jsonDecode(resp.body) as Map<String, dynamic>);
    await prefs.setString(_kCachedMeta, jsonEncode(meta.toJson()));
    final newEtag = resp.headers['etag'];
    if (newEtag != null && newEtag.isNotEmpty) {
      await prefs.setString(_kCachedEtag, newEtag);
    }

    return OtaCheckResult(
      installed: installed,
      latest: meta,
      hasUpdate: meta.versionCode > installed.versionCode,
    );
  }

  static Future<String> downloadAndInstall(
    String baseUrl,
    String readToken,
    AppReleaseMeta meta, {
    void Function(int receivedBytes, int totalBytes, String status)? onProgress,
  }) async {
    if (!isAndroid) {
      throw UnsupportedError('Instalacao OTA de APK disponivel apenas no Android.');
    }
    final info = await getInstalledInfo();
    if (!info.canInstallPackages) {
      await openInstallSettings();
      return 'permission_required';
    }

    final clean = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    final otaDir = Directory('${info.cacheDir}/ota');
    if (await otaDir.exists()) {
      await otaDir.delete(recursive: true);
    }
    await otaDir.create(recursive: true);

    final apkFile = File('${otaDir.path}/update-${meta.version}.apk');
    final sink = apkFile.openWrite();
    final hasher = Sha256().newHashSink();
    var received = 0;

    try {
      for (var i = 0; i < meta.chunks; i++) {
        onProgress?.call(
          received,
          meta.size,
          'Baixando parte ${i + 1}/${meta.chunks}...',
        );
        final uri = Uri.parse('$clean/v1/app/apk/chunk/$i?release=${meta.releaseId}');
        final resp = await http.get(
          uri,
          headers: {
            if (readToken.trim().isNotEmpty) 'Authorization': 'Bearer ${readToken.trim()}',
          },
        ).timeout(const Duration(seconds: 60));

        if (resp.statusCode != 200) {
          throw Exception('HTTP ${resp.statusCode} ao baixar parte ${i + 1}/${meta.chunks}.');
        }
        final bytes = resp.bodyBytes;
        sink.add(bytes);
        hasher.add(bytes);
        received += bytes.length;
        onProgress?.call(received, meta.size, 'Baixando parte ${i + 1}/${meta.chunks}...');
      }
      await sink.flush();
      await sink.close();
    } catch (e) {
      await sink.close();
      if (await apkFile.exists()) {
        await apkFile.delete();
      }
      rethrow;
    }

    onProgress?.call(received, meta.size, 'Verificando integridade SHA-256...');
    hasher.close();
    final digest = await hasher.hash();
    final hex = digest.bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
    if (hex != meta.sha256.toLowerCase()) {
      if (await apkFile.exists()) {
        await apkFile.delete();
      }
      throw Exception('Checksum SHA-256 divergente! Download descartado por seguranca.');
    }

    onProgress?.call(received, meta.size, 'Abrindo instalador do Android...');
    await _channel.invokeMethod<void>('installApk', {'path': apkFile.path});
    return 'launched';
  }
}
