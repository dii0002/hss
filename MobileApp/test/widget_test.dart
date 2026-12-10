import 'package:flutter_test/flutter_test.dart';
import 'package:san_mobile/main.dart';

void main() {
  testWidgets('Негізгі экран мен төменгі навигация көрсетіледі', (tester) async {
    await tester.pumpWidget(const SanMobileApp());
    expect(find.text('SÄN  ·  ATELIER'), findsOneWidget);
    expect(find.text('Басты бет'), findsOneWidget);
    expect(find.text('Қызметтер'), findsOneWidget);
    expect(find.text('Профиль'), findsOneWidget);
  });
  testWidgets('Навигация қызметтер мен профильге ауысады', (tester) async {
    await tester.pumpWidget(const SanMobileApp());
    await tester.tap(find.text('Профиль')); await tester.pumpAndSettle();
    expect(find.text('Жеке кабинет'), findsOneWidget);
    await tester.tap(find.text('Қызметтер')); await tester.pumpAndSettle();
    expect(find.byType(TextField), findsOneWidget);
  });
}
