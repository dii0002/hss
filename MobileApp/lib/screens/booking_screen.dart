import 'package:flutter/material.dart';
import '../data/salon_api.dart';
import '../theme.dart';
import '../models/service.dart';

class BookingScreen extends StatefulWidget {
  const BookingScreen(
      {super.key, required this.api, required this.service, this.existing});
  final SalonApi api;
  final SalonService service;
  final Map<String, dynamic>? existing;
  @override
  State<BookingScreen> createState() => _BookingScreenState();
}

class _BookingScreenState extends State<BookingScreen> {
  late DateTime date =
      DateUtils.dateOnly(DateTime.now()).add(const Duration(days: 1));
  late Future<List<Map<String, dynamic>>> request = widget.api.slots(
      date, widget.service.id,
      appointmentId: widget.existing?['id'] as int?);
  Map<String, dynamic>? selected;
  bool busy = false;
  void reload() => setState(() {
        selected = null;
        request = widget.api.slots(date, widget.service.id,
            appointmentId: widget.existing?['id'] as int?);
      });
  Future<void> chooseDate() async {
    final picked = await showDatePicker(
        context: context,
        initialDate: date,
        firstDate: DateUtils.dateOnly(DateTime.now()),
        lastDate:
            DateUtils.dateOnly(DateTime.now()).add(const Duration(days: 90)));
    if (picked != null) {
      date = picked;
      reload();
    }
  }

  Future<void> submit() async {
    if (!widget.api.isSignedIn) {
      ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Алдымен профильден жүйеге кіріңіз.')));
      return;
    }
    if (selected == null) {
      ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Қолжетімді уақытты таңдаңыз.')));
      return;
    }
    setState(() => busy = true);
    try {
      final profile = await widget.api.bootstrap();
      final me = Map<String, dynamic>.from(profile['me'] as Map);
      await widget.api.saveAppointment(
          clientId: me['id'] as int,
          serviceId: widget.service.id,
          slot: selected!,
          existing: widget.existing);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text(widget.existing == null
              ? 'Жазба сәтті қосылды.'
              : 'Қабылдау уақыты өзгертілді.')));
      Navigator.pop(context, true);
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Операция орындалмады: $e')));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(
          title: Text(widget.existing == null
              ? 'Қабылдауға жазылу'
              : 'Уақытын ауыстыру')),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        Card(
            color: panel,
            child: ListTile(
                title: Text(widget.service.name),
                subtitle: Text(
                    '${widget.service.price} ₸ · ${widget.service.minutes} минут'))),
        const SizedBox(height: 18),
        const Text('Күнін таңдаңыз'),
        OutlinedButton.icon(
            onPressed: chooseDate,
            icon: const Icon(Icons.calendar_month),
            label: Text(
                '${date.day.toString().padLeft(2, '0')}.${date.month.toString().padLeft(2, '0')}.${date.year}')),
        const SizedBox(height: 16),
        const Text('Бос уақыт'),
        FutureBuilder<List<Map<String, dynamic>>>(
            future: request,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting)
                return const Padding(
                    padding: EdgeInsets.all(24),
                    child: Center(child: CircularProgressIndicator()));
              if (snapshot.hasError)
                return Column(children: [
                  Text('Уақыттар жүктелмеді: ${snapshot.error}'),
                  TextButton(onPressed: reload, child: const Text('Қайта көру'))
                ]);
              final slots = snapshot.data ?? [];
              if (slots.isEmpty)
                return const Padding(
                    padding: EdgeInsets.all(16),
                    child:
                        Text('Бұл күнге бос уақыт жоқ. Басқа күнді таңдаңыз.'));
              return Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: slots.map((slot) {
                    final start =
                        DateTime.parse(slot['startsAt'] as String).toLocal();
                    final label =
                        '${start.hour.toString().padLeft(2, '0')}:${start.minute.toString().padLeft(2, '0')}';
                    return ChoiceChip(
                        label: Text(label),
                        selected: selected?['startsAt'] == slot['startsAt'] &&
                            selected?['masterId'] == slot['masterId'],
                        onSelected: (_) => setState(() => selected = slot));
                  }).toList());
            }),
        const SizedBox(height: 24),
        FilledButton(
            onPressed: busy ? null : submit,
            child: busy
                ? const CircularProgressIndicator()
                : Text(widget.existing == null
                    ? 'Жазбаны сақтау'
                    : 'Өзгерісті сақтау')),
      ]));
}
