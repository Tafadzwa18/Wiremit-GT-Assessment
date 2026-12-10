import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

/// Where the Task 3 API runs. Override with:
///   flutter run --dart-define=API_URL=http://192.168.1.20:8000
/// The Android emulator reaches the host machine at 10.0.2.2, not localhost.
String _defaultBaseUrl() {
  const fromEnv = String.fromEnvironment('API_URL');
  if (fromEnv.isNotEmpty) return fromEnv;
  if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
    return 'http://10.0.2.2:8000';
  }
  return 'http://localhost:8000';
}

class ApiException implements Exception {
  ApiException(this.message);
  final String message;
  @override
  String toString() => message;
}

class Customer {
  Customer(this.id, this.fullName);
  final int id;
  final String fullName;
  factory Customer.fromJson(Map<String, dynamic> j) => Customer(j['id'], j['fullName']);
}

class Recipient {
  Recipient(this.id, this.fullName);
  final int id;
  final String fullName;
  factory Recipient.fromJson(Map<String, dynamic> j) => Recipient(j['id'], j['fullName']);
}

class Transfer {
  Transfer({
    required this.id,
    required this.recipientName,
    required this.amount,
    required this.fee,
    required this.total,
    required this.status,
    required this.createdAt,
  });

  final int id;
  final String recipientName;
  // Money stays a string ("103.00") exactly as the API sent it: no doubles.
  final String amount;
  final String fee;
  final String total;
  final String status;
  final DateTime createdAt;

  factory Transfer.fromJson(Map<String, dynamic> j) => Transfer(
        id: j['id'],
        recipientName: j['recipientName'],
        amount: j['amount'],
        fee: j['fee'],
        total: j['total'],
        status: j['status'],
        createdAt: DateTime.parse(j['createdAt']).toLocal(),
      );
}

class WiremitApi {
  WiremitApi({String? baseUrl, http.Client? client})
      : baseUrl = baseUrl ?? _defaultBaseUrl(),
        _client = client ?? http.Client();

  final String baseUrl;
  final http.Client _client;

  Future<dynamic> _send(String method, String path, [Map<String, dynamic>? body]) async {
    final uri = Uri.parse('$baseUrl$path');
    final http.Response res;
    try {
      final req = http.Request(method, uri)..headers['Content-Type'] = 'application/json';
      if (body != null) req.body = jsonEncode(body);
      res = await http.Response.fromStream(await _client.send(req));
    } catch (_) {
      throw ApiException("Can't reach the API at $baseUrl. Is it running?");
    }
    final decoded = res.body.isEmpty ? null : jsonDecode(res.body);
    if (res.statusCode >= 400) {
      final message = decoded is Map ? decoded['message'] : null;
      throw ApiException(message ?? 'Request failed (${res.statusCode})');
    }
    return decoded;
  }

  Future<List<Customer>> customers() async =>
      (await _send('GET', '/customers') as List).map((j) => Customer.fromJson(j)).toList();

  Future<List<Recipient>> recipients(int customerId) async =>
      (await _send('GET', '/customers/$customerId/recipients') as List)
          .map((j) => Recipient.fromJson(j))
          .toList();

  Future<List<Transfer>> transfers(int customerId, {String? status}) async {
    final query = status == null ? '' : '?status=$status';
    return (await _send('GET', '/customers/$customerId/transfers$query') as List)
        .map((j) => Transfer.fromJson(j))
        .toList();
  }

  Future<Transfer> createTransfer(int customerId, int recipientId, String amount) async =>
      Transfer.fromJson(await _send('POST', '/transfers', {
        'customerId': customerId,
        'recipientId': recipientId,
        'amount': amount, // sent as typed; the API validates it
      }));

  Future<Transfer> cancel(int transferId) async =>
      Transfer.fromJson(await _send('PATCH', '/transfers/$transferId/cancel'));
}
