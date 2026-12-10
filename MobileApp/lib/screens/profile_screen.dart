import 'package:flutter/material.dart';
import '../data/salon_api.dart';
import '../models/service.dart';
import '../theme.dart';
import 'booking_screen.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key, required this.api});
  final SalonApi api;
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  Future<Map<String, dynamic>>? request;
  void refresh() => setState(
      () => request = widget.api.isSignedIn ? widget.api.bootstrap() : null);
  @override
  Widget build(BuildContext context) {
    final signedIn = widget.api.isSignedIn;
    return ListView(padding: const EdgeInsets.all(22), children: [
      const Text('Жеке кабинет', style: TextStyle(fontSize: 25)),
      const SizedBox(height: 18),
      Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
              color: panel,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: line)),
          child: Row(children: [
            const CircleAvatar(
                backgroundColor: Color(0xFF39342C),
                child: Icon(Icons.person, color: sand)),
            const SizedBox(width: 14),
            Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(signedIn ? 'SÄN клиенті' : 'Қош келдіңіз'),
              Text(
                  signedIn
                      ? 'Аккаунтқа сәтті кірдіңіз'
                      : 'Аккаунтыңызға кіріңіз',
                  style: const TextStyle(color: muted))
            ])
          ])),
      const SizedBox(height: 18),
      if (!signedIn)
        ListTile(
            leading: const Icon(Icons.login, color: sand),
            title: const Text('Кіру'),
            subtitle: const Text('Жазбаларды басқару үшін кіріңіз'),
            onTap: () => showDialog<void>(
                context: context,
                builder: (_) =>
                    LoginDialog(api: widget.api, onSuccess: refresh))),
      if (signedIn) ...[
        const Text('Менің қабылдауларым', style: TextStyle(fontSize: 19)),
        FutureBuilder<Map<String, dynamic>>(
            future: request ??= widget.api.bootstrap(),
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting)
                return const Padding(
                    padding: EdgeInsets.all(24),
                    child: Center(child: CircularProgressIndicator()));
              if (snapshot.hasError)
                return Column(children: [
                  Text('Жазбалар жүктелмеді: ${snapshot.error}'),
                  TextButton(
                      onPressed: refresh, child: const Text('Қайта көру'))
                ]);
              final data = snapshot.data ?? {};
              final appointments = List<Map<String, dynamic>>.from(
                      data['appointments'] as List? ?? const [])
                  .where((a) => (a['status'] as String?) != 'Cancelled')
                  .toList()
                ..sort((a, b) => (b['startsAt'] as String)
                    .compareTo(a['startsAt'] as String));
              if (appointments.isEmpty)
                return const Padding(
                    padding: EdgeInsets.all(14),
                    child: Text('Әзірге қабылдау жазбасы жоқ.'));
              final items = List<Map<String, dynamic>>.from(
                  data['appointmentServices'] as List? ?? const []);
              final services = List<Map<String, dynamic>>.from(
                  data['services'] as List? ?? const []);
              final masters = List<Map<String, dynamic>>.from(
                  data['users'] as List? ?? const []);
              return Column(
                  children: appointments.map((appointment) {
                final apId = appointment['id'];
                final ids = items
                    .where((x) => x['appointmentId'] == apId)
                    .map((x) => x['serviceId'])
                    .toSet();
                final names = services
                    .where((x) => ids.contains(x['id']))
                    .map((x) => x['name'].toString())
                    .join(', ');
                final masterNames = masters
                    .where((x) => x['id'] == appointment['masterId'])
                    .map((x) => x['fullName'].toString())
                    .toList();
                final master =
                    masterNames.isEmpty ? 'Шебер' : masterNames.first;
                final starts =
                    DateTime.parse(appointment['startsAt'] as String).toLocal();
                final status = appointment['status'] as String? ?? 'Booked';
                final statusLabel = const {
                      'Booked': 'Жоспарланған',
                      'Waiting': 'Кезекте',
                      'InProgress': 'Қызмет көрсетілуде',
                      'Completed': 'Аяқталды',
                      'Paid': 'Төленді',
                      'Closed': 'Жабылды',
                      'NoShow': 'Келмеді'
                    }[status] ??
                    status;
                return Card(
                    color: panel,
                    child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(names.isEmpty ? 'Қабылдау' : names,
                                  style: const TextStyle(
                                      fontWeight: FontWeight.w600)),
                              const SizedBox(height: 6),
                              Text(
                                  '${starts.day.toString().padLeft(2, '0')}.${starts.month.toString().padLeft(2, '0')}.${starts.year} · ${starts.hour.toString().padLeft(2, '0')}:${starts.minute.toString().padLeft(2, '0')}'),
                              Text('$master · $statusLabel',
                                  style: const TextStyle(color: muted)),
                              if (status == 'Booked' || status == 'Waiting')
                                Wrap(alignment: WrapAlignment.end, children: [
                                  TextButton(
                                      onPressed: ids.isEmpty
                                          ? null
                                          : () async {
                                              final matched = services
                                                  .map(SalonService.fromJson)
                                                  .where(
                                                      (s) => ids.contains(s.id))
                                                  .toList();
                                              if (matched.isEmpty) return;
                                              final service = matched.first;
                                              final changed = await Navigator.push<
                                                      bool>(
                                                  context,
                                                  MaterialPageRoute(
                                                      builder: (_) =>
                                                          BookingScreen(
                                                              api: widget.api,
                                                              service: service,
                                                              existing:
                                                                  appointment)));
                                              if (changed == true) refresh();
                                            },
                                      child: const Text('Уақытын өзгерту')),
                                  if (status == 'Booked')
                                    TextButton(
                                        onPressed: () async {
                                          final confirm =
                                              await showDialog<bool>(
                                                  context: context,
                                                  builder: (dialogContext) =>
                                                      AlertDialog(
                                                        title: const Text(
                                                            'Қабылдаудан бас тарту'),
                                                        content: const Text(
                                                            'Осы қабылдаудан бас тартқыңыз келе ме?'),
                                                        actions: [
                                                          TextButton(
                                                              onPressed: () =>
                                                                  Navigator.pop(
                                                                      dialogContext,
                                                                      false),
                                                              child: const Text(
                                                                  'Қайту')),
                                                          FilledButton(
                                                              onPressed: () =>
                                                                  Navigator.pop(
                                                                      dialogContext,
                                                                      true),
                                                              child: const Text(
                                                                  'Бас тарту'))
                                                        ],
                                                      ));
                                          if (confirm != true) return;
                                          try {
                                            await widget.api
                                                .cancelAppointment(appointment);
                                            refresh();
                                          } catch (e) {
                                            if (context.mounted)
                                              ScaffoldMessenger.of(context)
                                                  .showSnackBar(SnackBar(
                                                      content: Text(
                                                          'Бас тарту орындалмады: $e')));
                                          }
                                        },
                                        child: const Text('Бас тарту')),
                                ]),
                            ])));
              }).toList());
            }),
      ],
      const Divider(color: line),
      ListTile(
          leading: const Icon(Icons.info_outline),
          title: const Text('SÄN atelier'),
          subtitle: const Text('Шаштаразға онлайн жазылу жүйесі')),
    ]);
  }
}

class LoginDialog extends StatefulWidget {
  const LoginDialog({super.key, required this.api, required this.onSuccess});
  final SalonApi api;
  final VoidCallback onSuccess;
  @override
  State<LoginDialog> createState() => _LoginDialogState();
}

class _LoginDialogState extends State<LoginDialog> {
  final email = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (email.text.trim().isEmpty || password.text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Электрондық пошта мен құпиясөзді енгізіңіз.')));
      return;
    }
    setState(() => busy = true);
    try {
      await widget.api.signIn(email.text, password.text);
      if (!mounted) return;
      Navigator.pop(context);
      widget.onSuccess();
      ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Жүйеге сәтті кірдіңіз.')));
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Кіру орындалмады: $e')));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
          title: const Text('Жүйеге кіру'),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(
                controller: email,
                keyboardType: TextInputType.emailAddress,
                decoration: const InputDecoration(
                    labelText: 'Электрондық пошта немесе телефон')),
            const SizedBox(height: 12),
            TextField(
                controller: password,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Құпиясөз'))
          ]),
          actions: [
            TextButton(
                onPressed: busy ? null : () => Navigator.pop(context),
                child: const Text('Жабу')),
            FilledButton(
                onPressed: busy ? null : submit,
                child: busy
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Кіру'))
          ]);
}
