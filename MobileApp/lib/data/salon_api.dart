import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/services.dart';
import '../models/service.dart';

class SalonApi {
  static const _settings = MethodChannel('san.atelier/settings');

  SalonApi({http.Client? client, String? baseUrl})
      : baseUrl = _normalizeBaseUrl(
          baseUrl ??
              const String.fromEnvironment(
                'SALON_API',
                defaultValue: 'http://10.0.2.2:8018',
              ),
        ),
        _client = client ?? http.Client();
  final http.Client _client;
  String baseUrl;
  String? _cookie;
  bool get isSignedIn => _cookie != null;

  static Future<String?> readSavedBaseUrl() =>
      _settings.invokeMethod<String>('getApiBaseUrl');

  static Future<void> saveBaseUrl(String value) =>
      _settings.invokeMethod<void>('setApiBaseUrl', {'value': value});

  static String _normalizeBaseUrl(String value) =>
      value.trim().replaceAll(RegExp(r'/+$'), '');

  void setBaseUrl(String value) {
    final normalized = _normalizeBaseUrl(value);
    if (normalized != baseUrl) {
      baseUrl = normalized;
      _cookie = null;
    }
  }

  Future<Map<String, dynamic>> checkHealth({String? url}) async {
    final target = _normalizeBaseUrl(url ?? baseUrl);
    final response = await _client.get(Uri.parse('$target/api/health'));
    if (response.statusCode != 200) {
      throw ApiException(_message(response), response.statusCode);
    }
    return Map<String, dynamic>.from(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map,
    );
  }

  Future<void> signIn(String login, String password) async {
    final response = await _client.post(Uri.parse('$baseUrl/api/auth/login'),
        headers: {'Content-Type': 'application/json', 'X-Salon-Request': '1'},
        body: jsonEncode({'login': login.trim(), 'password': password}));
    if (response.statusCode != 200)
      throw ApiException(_message(response), response.statusCode);
    _cookie = response.headers['set-cookie']?.split(';').first;
    if (_cookie == null)
      throw const ApiException('Сервер сессия cookie-ін жібермеді.', 500);
  }

  Future<List<SalonService>> services({String search = ''}) async {
    final uri = Uri.parse('$baseUrl/api/public/catalog');
    final response = await _client.get(uri, headers: _headers);
    if (response.statusCode != 200)
      throw ApiException(_message(response), response.statusCode);
    final decoded = jsonDecode(utf8.decode(response.bodyBytes));
    final rows =
        decoded is List ? decoded : (decoded['services'] as List? ?? const []);
    final all = rows
        .map((row) =>
            SalonService.fromJson(Map<String, dynamic>.from(row as Map)))
        .toList();
    final query = search.trim().toLowerCase();
    return query.isEmpty
        ? all
        : all
            .where((service) => '${service.name} ${service.description}'
                .toLowerCase()
                .contains(query))
            .toList();
  }

  Future<Map<String, dynamic>> bootstrap() async {
    final r = await _client.get(Uri.parse('$baseUrl/api/bootstrap'),
        headers: _headers);
    if (r.statusCode != 200) throw ApiException(_message(r), r.statusCode);
    return Map<String, dynamic>.from(
        jsonDecode(utf8.decode(r.bodyBytes)) as Map);
  }

  Future<List<Map<String, dynamic>>> slots(DateTime date, int serviceId,
      {int? appointmentId}) async {
    final query = <String, String>{
      'date':
          '${date.year.toString().padLeft(4, '0')}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}',
      'serviceIds': '$serviceId',
      if (appointmentId != null) 'appointmentId': '$appointmentId',
    };
    final r = await _client.get(
        Uri.parse('$baseUrl/api/public/slots').replace(queryParameters: query),
        headers: _headers);
    if (r.statusCode != 200) throw ApiException(_message(r), r.statusCode);
    final data = jsonDecode(utf8.decode(r.bodyBytes)) as Map;
    return (data['slots'] as List)
        .map((x) => Map<String, dynamic>.from(x as Map))
        .toList();
  }

  Future<void> saveAppointment(
      {required int clientId,
      required int serviceId,
      required Map<String, dynamic> slot,
      Map<String, dynamic>? existing}) async {
    final body = jsonEncode({
      'clientId': clientId,
      'masterId': slot['masterId'],
      'workplaceId': slot['workplaceId'],
      'startsAt': slot['startsAt'],
      'serviceIds': [serviceId],
      'notes': null,
      'source': 'Booking',
      'version': existing?['version'],
    });
    final uri = Uri.parse(
        '$baseUrl/api/appointments${existing == null ? '' : '/${existing['id']}'}');
    final r = existing == null
        ? await _client.post(uri,
            headers: {..._headers, 'Content-Type': 'application/json'},
            body: body)
        : await _client.put(uri,
            headers: {..._headers, 'Content-Type': 'application/json'},
            body: body);
    if (r.statusCode < 200 || r.statusCode >= 300)
      throw ApiException(_message(r), r.statusCode);
  }

  Future<void> cancelAppointment(Map<String, dynamic> appointment) async {
    final uri =
        Uri.parse('$baseUrl/api/appointments/${appointment['id']}/status');
    final r = await _client.put(uri,
        headers: {..._headers, 'Content-Type': 'application/json'},
        body: jsonEncode(
            {'status': 'Cancelled', 'version': appointment['version']}));
    if (r.statusCode < 200 || r.statusCode >= 300)
      throw ApiException(_message(r), r.statusCode);
  }

  Map<String, String> get _headers => {
        'Accept': 'application/json',
        'X-Salon-Request': '1',
        if (_cookie != null) 'Cookie': _cookie!
      };
  String _message(http.Response r) {
    try {
      return (jsonDecode(utf8.decode(r.bodyBytes)) as Map)['error']
              ?.toString() ??
          'Сұрауды орындау мүмкін болмады.';
    } catch (_) {
      return 'Сервермен байланыс қатесі (${r.statusCode}).';
    }
  }
}

class ApiException implements Exception {
  const ApiException(this.message, this.statusCode);
  final String message;
  final int statusCode;
  @override
  String toString() => message;
}
