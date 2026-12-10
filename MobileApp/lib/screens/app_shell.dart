import 'package:flutter/material.dart';

import '../data/salon_api.dart';
import '../theme.dart';
import 'home_screen.dart';
import 'profile_screen.dart';
import 'services_screen.dart';

class AppShell extends StatefulWidget {
  const AppShell({super.key});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int index = 0;
  final api = SalonApi();

  @override
  void initState() {
    super.initState();
    _loadApiAddress();
  }

  Future<void> _loadApiAddress() async {
    final saved = await SalonApi.readSavedBaseUrl();
    if (saved != null && saved.isNotEmpty && mounted) {
      setState(() => api.setBaseUrl(saved));
    }
  }

  Future<void> _openConnectionSettings() async {
    final saved = await showDialog<bool>(
      context: context,
      builder: (_) => ConnectionSettingsDialog(api: api),
    );
    if (saved == true && mounted) {
      setState(() {});
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('Сервер мекенжайы сақталды. Қайта кіріңіз.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Text(
            'SÄN  ·  ATELIER',
            style: TextStyle(letterSpacing: 2, fontSize: 14),
          ),
          actions: [
            IconButton(
              tooltip: 'Серверге қосылу баптауы',
              onPressed: _openConnectionSettings,
              icon: const Icon(Icons.wifi_tethering),
            ),
          ],
        ),
        body: IndexedStack(
          index: index,
          children: [
            const HomeScreen(),
            ServicesScreen(api: api),
            ProfileScreen(api: api),
          ],
        ),
        bottomNavigationBar: NavigationBar(
          selectedIndex: index,
          onDestinationSelected: (value) => setState(() => index = value),
          destinations: const [
            NavigationDestination(
              icon: Icon(Icons.home_outlined),
              selectedIcon: Icon(Icons.home),
              label: 'Басты бет',
            ),
            NavigationDestination(
              icon: Icon(Icons.content_cut),
              label: 'Қызметтер',
            ),
            NavigationDestination(
              icon: Icon(Icons.person_outline),
              label: 'Профиль',
            ),
          ],
        ),
      );
}

class ConnectionSettingsDialog extends StatefulWidget {
  const ConnectionSettingsDialog({super.key, required this.api});

  final SalonApi api;

  @override
  State<ConnectionSettingsDialog> createState() =>
      _ConnectionSettingsDialogState();
}

class _ConnectionSettingsDialogState extends State<ConnectionSettingsDialog> {
  late final TextEditingController address =
      TextEditingController(text: widget.api.baseUrl);
  bool busy = false;
  String? error;

  @override
  void dispose() {
    address.dispose();
    super.dispose();
  }

  Future<void> _checkAndSave() async {
    final candidate = address.text.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.tryParse(candidate);
    if (uri == null ||
        !uri.hasAuthority ||
        uri.host.isEmpty ||
        !{'http', 'https'}.contains(uri.scheme)) {
      setState(
          () => error = 'Мекенжайды http://10.0.0.5:8018 түрінде енгізіңіз.');
      return;
    }

    setState(() {
      busy = true;
      error = null;
    });
    try {
      final result = await widget.api.checkHealth(url: candidate);
      if (result['status'] != 'ok' || result['application'] != 'SÄN-atelier') {
        throw const ApiException(
            'Бұл мекенжай SÄN серверіне тиесілі емес.', 404);
      }
      widget.api.setBaseUrl(candidate);
      await SalonApi.saveBaseUrl(candidate);
      if (mounted) Navigator.pop(context, true);
    } catch (_) {
      setState(() {
        error =
            'Серверге қосылмады. IP мекенжайын, Wi‑Fi желісін және сервердің қосулы екенін тексеріңіз.';
      });
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        title: const Text('Серверге қосылу'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Ноутбуктегі Start-Mobile.cmd іске қосулы болсын. Телефон мен ноутбук бір Wi‑Fi желісінде болуы керек.',
            ),
            const SizedBox(height: 16),
            TextField(
              controller: address,
              keyboardType: TextInputType.url,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Сервер мекенжайы',
                hintText: 'http://10.0.0.5:8018',
                prefixIcon: Icon(Icons.link),
              ),
            ),
            if (error != null) ...[
              const SizedBox(height: 12),
              Text(error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: busy ? null : () => Navigator.pop(context, false),
            child: const Text('Жабу'),
          ),
          FilledButton.icon(
            onPressed: busy ? null : _checkAndSave,
            icon: busy
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.wifi_find),
            label: Text(busy ? 'Тексерілуде' : 'Тексеру және сақтау'),
          ),
        ],
      );
}
