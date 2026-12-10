import 'package:flutter/material.dart';

import '../data/salon_api.dart';
import '../models/service.dart';
import '../theme.dart';
import 'booking_screen.dart';

class ServicesScreen extends StatefulWidget {
  const ServicesScreen({super.key, required this.api});

  final SalonApi api;

  @override
  State<ServicesScreen> createState() => _ServicesScreenState();
}

class _ServicesScreenState extends State<ServicesScreen> {
  final search = TextEditingController();
  late Future<List<SalonService>> request = widget.api.services();

  void reload() {
    setState(() => request = widget.api.services(search: search.text));
  }

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(18, 14, 18, 10),
          child: TextField(
            controller: search,
            onSubmitted: (_) => reload(),
            decoration: InputDecoration(
              hintText: 'Қызметті іздеу',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: IconButton(
                onPressed: reload,
                icon: const Icon(Icons.arrow_forward),
              ),
            ),
          ),
        ),
        Expanded(
          child: FutureBuilder<List<SalonService>>(
            future: request,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (snapshot.hasError) {
                return Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.wifi_off, color: sand, size: 34),
                        const SizedBox(height: 12),
                        Text(
                          'Қызметтер жүктелмеді: ${snapshot.error}',
                          textAlign: TextAlign.center,
                        ),
                        TextButton(
                          onPressed: reload,
                          child: const Text('Қайта көру'),
                        ),
                      ],
                    ),
                  ),
                );
              }

              final services = snapshot.data ?? const <SalonService>[];
              if (services.isEmpty) {
                return const Center(
                  child: Text('Сұрауыңызға сай қызмет табылмады.'),
                );
              }

              return RefreshIndicator(
                onRefresh: () async => reload(),
                child: ListView.builder(
                  padding: const EdgeInsets.all(14),
                  itemCount: services.length,
                  itemBuilder: (context, index) {
                    final service = services[index];
                    return Card(
                      color: panel,
                      child: ListTile(
                        title: Text(service.name),
                        subtitle: Text(
                          '${service.minutes} минут${service.description.isEmpty ? '' : '  ·  ${service.description}'}',
                        ),
                        trailing: Text(
                          '${service.price} ₸',
                          style: const TextStyle(color: sand),
                        ),
                        onTap: () => showModalBottomSheet<void>(
                          context: context,
                          builder: (_) => _ServiceSheet(
                            api: widget.api,
                            service: service,
                          ),
                        ),
                      ),
                    );
                  },
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _ServiceSheet extends StatelessWidget {
  const _ServiceSheet({required this.api, required this.service});

  final SalonApi api;
  final SalonService service;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              service.name,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            Text(
              '${service.price} ₸  ·  ${service.minutes} минут',
              style: const TextStyle(color: sand),
            ),
            if (service.description.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(service.description),
              ),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: () {
                  Navigator.pop(context);
                  Navigator.push(
                    context,
                    MaterialPageRoute<void>(
                      builder: (_) => BookingScreen(
                        api: api,
                        service: service,
                      ),
                    ),
                  );
                },
                child: const Text('Қабылдауға жазылу'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
