class SalonService {
  const SalonService(
      {required this.id,
      required this.name,
      required this.price,
      required this.minutes,
      this.description = ''});
  final int id;
  final String name;
  final num price;
  final int minutes;
  final String description;
  factory SalonService.fromJson(Map<String, dynamic> json) => SalonService(
        id: json['id'] as int,
        name: (json['name'] ?? json['serviceName'] ?? 'Қызмет') as String,
        price: (json['basePrice'] ?? 0) as num,
        minutes: (json['durationMinutes'] ?? 30) as int,
        description: (json['description'] ?? '') as String,
      );
}
