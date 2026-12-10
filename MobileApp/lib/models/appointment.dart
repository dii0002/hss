class SalonAppointment {
  const SalonAppointment(
      {required this.id,
      required this.serviceName,
      required this.masterName,
      required this.date,
      required this.time,
      required this.status});
  final int id;
  final String serviceName, masterName, date, time, status;
}
