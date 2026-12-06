"""
Seed hostel infrastructure: buildings, rooms, bed spaces, and rules.

Usage: python manage.py seed_hostels
"""
from django.core.management.base import BaseCommand
from portals.models import Hostel, HostelRoom, BedSpace, HostelRule


HOSTEL_DEFS = [
    {
        'name': 'Male Hostel A',
        'campus': 'Yenagoa',
        'gender': 'male',
        'condition_notes': 'Well-ventilated rooms, 24/7 security, common room, study area, borehole water supply.',
        'rooms': [
            {'room_number': 'A101', 'beds_count': 4},
            {'room_number': 'A102', 'beds_count': 4},
            {'room_number': 'A103', 'beds_count': 4},
            {'room_number': 'A104', 'beds_count': 4},
            {'room_number': 'A105', 'beds_count': 4},
            {'room_number': 'A106', 'beds_count': 4},
            {'room_number': 'A107', 'beds_count': 4},
            {'room_number': 'A108', 'beds_count': 4},
            {'room_number': 'A109', 'beds_count': 4},
            {'room_number': 'A110', 'beds_count': 4},
        ],
    },
    {
        'name': 'Male Hostel B',
        'campus': 'Yenagoa',
        'gender': 'male',
        'condition_notes': 'Newer block, en-suite bathrooms on each floor, common TV lounge.',
        'rooms': [
            {'room_number': 'B101', 'beds_count': 4},
            {'room_number': 'B102', 'beds_count': 4},
            {'room_number': 'B103', 'beds_count': 4},
            {'room_number': 'B104', 'beds_count': 4},
            {'room_number': 'B105', 'beds_count': 4},
            {'room_number': 'B106', 'beds_count': 4},
            {'room_number': 'B107', 'beds_count': 4},
            {'room_number': 'B108', 'beds_count': 4},
        ],
    },
    {
        'name': 'Female Hostel A',
        'campus': 'Yenagoa',
        'gender': 'female',
        'condition_notes': 'Secure facility with female warden, common room, laundry area, strict visitor policy.',
        'rooms': [
            {'room_number': 'FA101', 'beds_count': 4},
            {'room_number': 'FA102', 'beds_count': 4},
            {'room_number': 'FA103', 'beds_count': 4},
            {'room_number': 'FA104', 'beds_count': 4},
            {'room_number': 'FA105', 'beds_count': 4},
            {'room_number': 'FA106', 'beds_count': 4},
            {'room_number': 'FA107', 'beds_count': 4},
            {'room_number': 'FA108', 'beds_count': 4},
            {'room_number': 'FA109', 'beds_count': 4},
            {'room_number': 'FA110', 'beds_count': 4},
        ],
    },
    {
        'name': 'Female Hostel B',
        'campus': 'Sampou',
        'gender': 'female',
        'condition_notes': 'Quiet environment near lecture halls, study carrels, 24/7 security post.',
        'rooms': [
            {'room_number': 'FB101', 'beds_count': 4},
            {'room_number': 'FB102', 'beds_count': 4},
            {'room_number': 'FB103', 'beds_count': 4},
            {'room_number': 'FB104', 'beds_count': 4},
            {'room_number': 'FB105', 'beds_count': 4},
            {'room_number': 'FB106', 'beds_count': 4},
        ],
    },
    {
        'name': 'Male Hostel C',
        'campus': 'Sampou',
        'gender': 'male',
        'condition_notes': 'Postgraduate-friendly block, quieter floors, dedicated study rooms.',
        'rooms': [
            {'room_number': 'C101', 'beds_count': 4},
            {'room_number': 'C102', 'beds_count': 4},
            {'room_number': 'C103', 'beds_count': 4},
            {'room_number': 'C104', 'beds_count': 4},
            {'room_number': 'C105', 'beds_count': 4},
            {'room_number': 'C106', 'beds_count': 4},
        ],
    },
]

RULES = [
    {
        'title': 'Quiet Hours',
        'description': 'Noise-making, loud music, or disruptive behaviour is prohibited between 10:00 PM and 6:00 AM.',
        'penalty': 'First offence: written warning. Second: fine of ₦5,000. Third: suspension from hostel for 2 weeks.',
        'category': 'conduct',
        'display_order': 1,
    },
    {
        'title': 'Visitor Policy',
        'description': 'Visitors are allowed only in the common room between 10:00 AM and 8:00 PM. Overnight visitors are not permitted under any circumstance.',
        'penalty': 'Unauthorised visitors: immediate eviction consideration and ₦10,000 fine.',
        'category': 'visitors',
        'display_order': 2,
    },
    {
        'title': 'Cleanliness',
        'description': 'Students must keep their rooms and common areas clean. Waste must be disposed of properly. No littering in corridors or bathrooms.',
        'penalty': 'Dirty room inspection: ₦2,000 fine. Repeated offences: deep cleaning charge of ₦5,000.',
        'category': 'cleanliness',
        'display_order': 3,
    },
    {
        'title': 'No Cooking in Rooms',
        'description': 'Cooking, use of hot plates, or open flames is prohibited in hostel rooms. Use designated kitchen areas only.',
        'penalty': 'First offence: confiscation of appliance + ₦5,000 fine. Fire hazard: immediate eviction.',
        'category': 'safety',
        'display_order': 4,
    },
    {
        'title': 'Damage to Property',
        'description': 'Students are responsible for any damage to hostel property, furniture, or fixtures caused by them or their guests.',
        'penalty': 'Full cost of repair/replacement plus ₦10,000 administrative charge.',
        'category': 'property',
        'display_order': 5,
    },
    {
        'title': 'Alcohol and Drugs',
        'description': 'Possession, consumption, or distribution of alcohol, hard drugs, or substances is strictly prohibited within hostel premises.',
        'penalty': 'Immediate eviction, suspension from university pending disciplinary hearing, and possible legal action.',
        'category': 'conduct',
        'display_order': 6,
    },
    {
        'title': 'Gate Closing Time',
        'description': 'Main gates close at 10:00 PM on weekdays and 11:00 PM on weekends. Late arrivals must sign the gate register.',
        'penalty': 'Repeated late arrivals: ₦1,000 fine per occurrence after third warning.',
        'category': 'security',
        'display_order': 7,
    },
    {
        'title': 'Subletting Prohibited',
        'description': 'Bed spaces are non-transferable. Subletting, swapping rooms, or allowing non-residents to occupy your space is forbidden.',
        'penalty': 'Immediate eviction and forfeiture of hostel fee for the session.',
        'category': 'conduct',
        'display_order': 8,
    },
    {
        'title': 'Payment Deadline',
        'description': 'Hostel accommodation fee of ₦100,000 must be paid within 4 days of accepting an allocation. Failure results in automatic release of the space.',
        'penalty': 'Space released to general pool; student may reapply if spaces remain.',
        'category': 'payment',
        'display_order': 9,
    },
    {
        'title': 'Fire Safety',
        'description': 'Tampering with fire alarms, extinguishers, or emergency exits is a serious offence. Evacuation drills are mandatory.',
        'penalty': 'Immediate eviction, ₦20,000 fine, and disciplinary action.',
        'category': 'safety',
        'display_order': 10,
    },
]


class Command(BaseCommand):
    help = 'Seed hostel buildings, rooms, bed spaces, and rules'

    def handle(self, *args, **options):
        hostels_created = 0
        rooms_created = 0
        spaces_created = 0

        for hdef in HOSTEL_DEFS:
            hostel, h_created = Hostel.objects.get_or_create(
                name=hdef['name'], campus=hdef['campus'],
                defaults={
                    'gender': hdef['gender'],
                    'condition_notes': hdef['condition_notes'],
                    'is_active': True,
                },
            )
            if h_created:
                hostels_created += 1
                self.stdout.write(f'  Created hostel: {hostel}')
            else:
                # Update condition notes if changed
                hostel.condition_notes = hdef['condition_notes']
                hostel.gender = hdef['gender']
                hostel.save(update_fields=['condition_notes', 'gender'])

            for rdef in hdef['rooms']:
                room, r_created = HostelRoom.objects.get_or_create(
                    hostel=hostel, room_number=rdef['room_number'],
                    defaults={'beds_count': rdef['beds_count'], 'is_active': True},
                )
                if r_created:
                    rooms_created += 1
                    # Generate bed spaces
                    for bed_num in range(1, rdef['beds_count'] + 1):
                        for pos in ('up', 'down'):
                            BedSpace.objects.get_or_create(
                                room=room, bed_number=bed_num, position=pos,
                                defaults={'status': 'available'},
                            )
                            spaces_created += 1

        rules_created = 0
        for rdef in RULES:
            _, created = HostelRule.objects.get_or_create(
                title=rdef['title'],
                defaults={
                    'description': rdef['description'],
                    'penalty': rdef['penalty'],
                    'category': rdef['category'],
                    'display_order': rdef['display_order'],
                    'is_active': True,
                },
            )
            if created:
                rules_created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Hostels: {hostels_created} created, Rooms: {rooms_created} created, '
            f'Bed spaces: {spaces_created} created, Rules: {rules_created} created'
        ))
        total_spaces = BedSpace.objects.count()
        self.stdout.write(f'Total bed spaces in system: {total_spaces}')
