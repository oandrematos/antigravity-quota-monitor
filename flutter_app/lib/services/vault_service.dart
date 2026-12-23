import 'dart:convert';
import 'dart:typed_data';
import 'package:cryptography/cryptography.dart';
import 'package:pointycastle/key_derivators/api.dart';
import 'package:pointycastle/key_derivators/scrypt.dart';

/// Decodificador E2EE .agvault v1 (Scrypt + AES-256-GCM) compativel com src/ag_quota/vault.py.
class VaultService {
  static final _aad = utf8.encode('agvault-v1');

  static Future<Map<String, dynamic>> decryptVault(String jsonEnvelope, String password) async {
    final env = jsonDecode(jsonEnvelope) as Map<String, dynamic>;
    if (env['format'] != 'agvault' || env['version'] != 1) {
      throw const FormatException('Formato .agvault invalido ou versao nao suportada.');
    }
    if (env['kdf'] != 'scrypt' || env['cipher'] != 'aes-256-gcm') {
      throw const FormatException('Algoritmo de criptografia nao suportado.');
    }
    final params = env['kdf_params'] as Map<String, dynamic>;
    final n = (params['n'] as num).toInt();
    final r = (params['r'] as num).toInt();
    final p = (params['p'] as num).toInt();
    final salt = Uint8List.fromList(base64Decode(env['salt_b64'] as String));
    final nonce = base64Decode(env['nonce_b64'] as String);
    final combined = base64Decode(env['ciphertext_b64'] as String);
    if (combined.length < 16) {
      throw const FormatException('Ciphertext .agvault corrompido.');
    }

    final scrypt = Scrypt()
      ..init(ScryptParameters(n, r, p, 32, salt));
    final derived = scrypt.process(Uint8List.fromList(utf8.encode(password)));
    final secretKey = SecretKey(derived);

    final cipherText = Uint8List.sublistView(combined, 0, combined.length - 16);
    final macBytes = Uint8List.sublistView(combined, combined.length - 16);
    final box = SecretBox(cipherText, nonce: nonce, mac: Mac(macBytes));

    final aes = AesGcm.with256bits();
    final plain = await aes.decrypt(box, secretKey: secretKey, aad: _aad);
    return jsonDecode(utf8.decode(plain)) as Map<String, dynamic>;
  }
}
