import 'package:flutter/material.dart';
import '../theme.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});
  @override
  Widget build(BuildContext context) =>
      ListView(padding: const EdgeInsets.all(22), children: [
        const Text('Шаш өнері. Сіздің мінезіңіз.',
            style: TextStyle(color: sand, letterSpacing: 1.5, fontSize: 12)),
        const SizedBox(height: 12),
        const Text('Өзіңізге жарасатын\nөзгеріс.',
            style: TextStyle(
                fontSize: 32, height: 1.15, fontWeight: FontWeight.w300)),
        const SizedBox(height: 22),
        Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
                color: panel,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: line)),
            child: const Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('SÄN ATELIER',
                      style: TextStyle(color: sand, letterSpacing: 2)),
                  SizedBox(height: 12),
                  Text('Сұлулық — егжей-тегжейде.',
                      style: TextStyle(fontSize: 19)),
                  SizedBox(height: 6),
                  Text('Өзіңізге уақыт бөліңіз. Жаңа сезім.',
                      style: TextStyle(color: muted))
                ])),
        const SizedBox(height: 28),
        const Text('Сіздің келесі қадамыңыз', style: TextStyle(fontSize: 20)),
        const SizedBox(height: 12),
        Card(
            child: ListTile(
                leading: const Icon(Icons.calendar_month, color: sand),
                title: const Text('Қабылдауға жазылыңыз'),
                subtitle: const Text('Шебер мен ыңғайлы уақытты таңдаңыз'),
                trailing: const Icon(Icons.arrow_forward_ios, size: 16),
                onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                    builder: (_) => const _BookingInfo())))),
      ]);
}

class _BookingInfo extends StatelessWidget {
  const _BookingInfo();
  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Жазылу')),
      body: const Padding(
          padding: EdgeInsets.all(28),
          child: Center(
              child: Text(
                  'Жазылуды аяқтау үшін аккаунтыңызға кіріп, қызметтер бөлімінен таңдаңыз.',
                  textAlign: TextAlign.center))));
}
