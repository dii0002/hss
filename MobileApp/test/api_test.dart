import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:san_mobile/data/salon_api.dart';

void main() {
  test('Кіру cookie-ді қабылдап, каталогты API-ден сүзеді', () async {
    final client = MockClient((request) async {
      if (request.url.path == '/api/auth/login') {
        expect(request.headers['X-Salon-Request'], '1');
        return http.Response('{}', 200, headers: {'set-cookie': 'SanLabs.Session=demo; Path=/'});
      }
      expect(request.url.path, '/api/public/catalog');
      expect(request.headers['Cookie'], 'SanLabs.Session=demo');
      return http.Response(jsonEncode({
        'services': [
          {'id': 1, 'name': 'Шаш қию', 'basePrice': 5000, 'durationMinutes': 30, 'description': 'Қысқа шаш'},
          {'id': 2, 'name': 'Бояу', 'basePrice': 12000, 'durationMinutes': 90, 'description': 'Түсті жаңарту'},
        ],
      }), 200, headers: {'content-type': 'application/json'});
    });
    final api = SalonApi(client: client, baseUrl: 'http://localhost:8018');
    await api.signIn('client@example.kz', 'secret');
    expect(api.isSignedIn, isTrue);
    final services = await api.services(search: 'қию');
    expect(services, hasLength(1));
    expect(services.single.name, 'Шаш қию');
  });

  test('Қате кіру сервердің қазақша хабарын қайтарады', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({'error': 'Кіру деректері дұрыс емес.'}),
          401,
          headers: {'content-type': 'application/json'},
        ));
    final api = SalonApi(client: client, baseUrl: 'http://localhost:8018');
    await expectLater(
      api.signIn('client@example.kz', 'wrong'),
      throwsA(isA<ApiException>().having((e) => e.statusCode, 'statusCode', 401)),
    );
  });
}
