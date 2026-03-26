import csv
import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.db.models import Q, Sum, Count
from django.views.decorators.http import require_POST
from .models import Student, StudentDocument, Complaint, Leave, AcademicYear
from .forms import StudentForm, StudentDocumentForm, ComplaintForm, LeaveForm, AcademicYearForm, COURSE_CHOICES


@login_required
def dashboard(request):
    current_year = AcademicYear.get_current()
    students = Student.objects.all()
    complaints = Complaint.objects.all()
    leaves = Leave.objects.all()

    hostel_stats = []
    for hostel_name in ['Boys Hostel 1', 'Boys Hostel 2', 'Boys Hostel 3', 'Boys Hostel 4']:
        hs = students.filter(hostel=hostel_name)
        paid = hs.filter(fees='Paid')
        hostel_stats.append({
            'name': hostel_name,
            'total': hs.count(),
            'paid': paid.count(),
            'pending': hs.filter(fees='Pending').count(),
            'collected': paid.aggregate(Sum('fee_amount'))['fee_amount__sum'] or 0,
        })

    recent_students = students[:5]
    recent_complaints = complaints[:5]

    ctx = {
        'total_students': students.count(),
        'rooms_occupied': students.exclude(room='').values('room').distinct().count(),
        'fee_paid': students.filter(fees='Paid').count(),
        'fee_pending': students.filter(fees='Pending').count(),
        'total_collected': students.filter(fees='Paid').aggregate(Sum('fee_amount'))['fee_amount__sum'] or 0,
        'open_complaints': complaints.filter(status='Open').count(),
        'pending_leaves': leaves.filter(status='Pending').count(),
        'hostel_stats': hostel_stats,
        'recent_students': recent_students,
        'recent_complaints': recent_complaints,
        'current_year': current_year,
        'all_years': AcademicYear.objects.all(),
    }
    return render(request, 'hostel/dashboard.html', ctx)


# ─── STUDENTS ─────────────────────────────────────────────────────────────────
@login_required
def student_list(request):
    qs = Student.objects.all()
    q = request.GET.get('q', '')
    hostel_filter = request.GET.get('hostel', '')
    cat_filter = request.GET.get('category', '')
    fee_filter = request.GET.get('fees', '')
    dept_filter = request.GET.get('department', '')
    year_filter = request.GET.get('academic_year', '')

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(aadhar__icontains=q) | Q(room__icontains=q) | Q(phone__icontains=q))
    if hostel_filter:
        qs = qs.filter(hostel=hostel_filter)
    if cat_filter:
        qs = qs.filter(category=cat_filter)
    if fee_filter:
        qs = qs.filter(fees=fee_filter)
    if dept_filter:
        qs = qs.filter(school=dept_filter)
    if year_filter:
        qs = qs.filter(academic_year_id=year_filter)

    from .models import SCHOOL_CHOICES
    ctx = {
        'students': qs,
        'q': q,
        'hostel_filter': hostel_filter,
        'cat_filter': cat_filter,
        'fee_filter': fee_filter,
        'dept_filter': dept_filter,
        'year_filter': year_filter,
        'total': qs.count(),
        'hostels': ['Boys Hostel 1', 'Boys Hostel 2', 'Boys Hostel 3', 'Boys Hostel 4'],
        'categories': ['General', 'OBC', 'SC', 'ST', 'VJNT', 'SBC', 'NT-A', 'NT-B', 'NT-C', 'EWS', 'DT'],
        'departments': SCHOOL_CHOICES,
        'all_years': AcademicYear.objects.all(),
        'current_year': AcademicYear.get_current(),
    }
    return render(request, 'hostel/student_list.html', ctx)


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    documents = student.documents.all()
    doc_form = StudentDocumentForm()
    doc_types_uploaded = list(documents.values_list('doc_type', flat=True))
    all_doc_types = StudentDocument.DOC_TYPE_CHOICES
    contact_info = [
        ('Phone', student.phone),
        ('Email', student.email),
        ('Father', student.father_name),
        ('Mother', student.mother_name),
        ('Guardian Phone', student.guardian_phone),
        ('Category', student.category),
    ]
    ctx = {
        'student': student,
        'documents': documents,
        'doc_form': doc_form,
        'doc_types_uploaded': doc_types_uploaded,
        'all_doc_types': all_doc_types,
        'missing_docs': [d for d in all_doc_types if d[0] not in doc_types_uploaded],
        'contact_info': contact_info,
    }
    return render(request, 'hostel/student_detail.html', ctx)


@login_required
def student_add(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'Student {student.name} added successfully!')
            return redirect('student_detail', pk=student.pk)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = StudentForm()
    return render(request, 'hostel/student_form.html', {'form': form, 'title': 'Add New Student', 'course_choices': COURSE_CHOICES})


@login_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student updated successfully!')
            return redirect('student_detail', pk=pk)
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = StudentForm(instance=student)
    return render(request, 'hostel/student_form.html', {'form': form, 'title': 'Edit Student', 'student': student, 'course_choices': COURSE_CHOICES})


@login_required
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        name = student.name
        student.delete()
        messages.success(request, f'Student {name} deleted.')
        return redirect('student_list')
    return render(request, 'hostel/confirm_delete.html', {'obj': student, 'type': 'Student'})


# ─── DOCUMENTS ─────────────────────────────────────────────────────────────────
@login_required
def upload_document(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk)
    if request.method == 'POST':
        doc_type = request.POST.get('doc_type')
        file = request.FILES.get('file')
        remarks = request.POST.get('remarks', '')

        if not file:
            messages.error(request, 'Please select a file to upload.')
            return redirect('student_detail', pk=student_pk)

        # Replace if already exists
        StudentDocument.objects.filter(student=student, doc_type=doc_type).delete()
        StudentDocument.objects.create(
            student=student,
            doc_type=doc_type,
            file=file,
            remarks=remarks,
            status='submitted',
        )
        messages.success(request, f'Document uploaded successfully!')
    return redirect('student_detail', pk=student_pk)


@login_required
def delete_document(request, pk):
    doc = get_object_or_404(StudentDocument, pk=pk)
    student_pk = doc.student.pk
    if request.method == 'POST':
        doc.file.delete(save=False)
        doc.delete()
        messages.success(request, 'Document deleted.')
    return redirect('student_detail', pk=student_pk)


@login_required
def update_doc_status(request, pk):
    doc = get_object_or_404(StudentDocument, pk=pk)
    if request.method == 'POST':
        doc.status = request.POST.get('status', doc.status)
        doc.save()
        messages.success(request, 'Document status updated.')
    return redirect('student_detail', pk=doc.student.pk)


# ─── ROOM GRID ─────────────────────────────────────────────────────────────────
@login_required
def room_grid(request):
    students = Student.objects.exclude(room='').values('hostel', 'room', 'name', 'course', 'year', 'fees', 'category', 'pk')

    occ = {}
    for s in students:
        key = f"{s['hostel']}|{s['room']}"
        if key not in occ:
            occ[key] = []
        occ[key].append(s)

    hostels_data = []
    def gen_rooms(g_start, g_end, f_start, f_end):
        r = []
        for i in range(g_start, g_end+1): r.append(f'G-{str(i).zfill(2)}')
        for i in range(f_start, f_end+1): r.append(f'F-{str(i).zfill(3)}')
        return r

    hostel_configs = [
        ('Boys Hostel 1', '#1a3a6e', gen_rooms(1,60,1,60)),
        ('Boys Hostel 2', '#0891b2', gen_rooms(61,90,61,90)),
        ('Boys Hostel 3', '#7c3aed', gen_rooms(1,14,101,119)),
        ('Boys Hostel 4', '#16a34a', gen_rooms(1,12,1,12)),
    ]

    unmatched_students = []

    for name, color, rooms in hostel_configs:
        room_set = set(rooms)
        room_data = []
        matched_keys = set()
        for room in rooms:
            key = f"{name}|{room}"
            studs = occ.get(key, [])
            matched_keys.add(key)
            room_data.append({'room': room, 'students': studs, 'occupied': len(studs) > 0})

        # Detect students with this hostel but a room code not in the grid
        for key, studs in occ.items():
            parts = key.split('|', 1)
            if len(parts) == 2 and parts[0] == name and key not in matched_keys:
                for s in studs:
                    unmatched_students.append({**s, 'stored_room': parts[1]})

        g_rooms = [r for r in room_data if r['room'].startswith('G')]
        f_rooms = [r for r in room_data if r['room'].startswith('F')]
        occupied_count = sum(1 for r in room_data if r['occupied'])
        hostels_data.append({
            'name': name, 'color': color,
            'g_rooms': g_rooms, 'f_rooms': f_rooms,
            'total': len(rooms), 'occupied': occupied_count,
            'empty': len(rooms) - occupied_count,
        })

    import json as json_mod
    hostels_json = json_mod.dumps([{
        'name': h['name'],
        'g_rooms': [{'room': r['room'], 'students': list(r['students']), 'occupied': r['occupied']} for r in h['g_rooms']],
        'f_rooms': [{'room': r['room'], 'students': list(r['students']), 'occupied': r['occupied']} for r in h['f_rooms']],
    } for h in hostels_data])
    hostel_colors = json_mod.dumps([h['color'] for h in hostels_data])
    return render(request, 'hostel/room_grid.html', {
        'hostels_data': hostels_data,
        'hostels_json': hostels_json,
        'hostel_colors': hostel_colors,
        'unmatched_students': unmatched_students,
    })


# ─── FEES ─────────────────────────────────────────────────────────────────────
@login_required
def fee_tracking(request):
    qs = Student.objects.all()
    q = request.GET.get('q', '')
    fee_filter = request.GET.get('fees', '')

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(aadhar__icontains=q) | Q(room__icontains=q))
    if fee_filter:
        qs = qs.filter(fees=fee_filter)

    total_paid = Student.objects.filter(fees='Paid').aggregate(Sum('fee_amount'))['fee_amount__sum'] or 0
    ctx = {
        'students': qs, 'q': q, 'fee_filter': fee_filter,
        'total_paid': total_paid,
        'pending_count': Student.objects.filter(fees='Pending').count(),
        'total_students': Student.objects.count(),
    }
    return render(request, 'hostel/fees.html', ctx)


@login_required
def update_fee(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.fees = request.POST.get('fees', student.fees)
        student.fee_amount = request.POST.get('fee_amount', student.fee_amount) or 0
        fee_paid_date = request.POST.get('fee_paid_date', '')
        student.fee_paid_date = fee_paid_date if fee_paid_date else None
        student.save()
        messages.success(request, f'Fee updated for {student.name}')
    return redirect('fee_tracking')


# ─── COMPLAINTS ─────────────────────────────────────────────────────────────────
@login_required
def complaint_list(request):
    qs = Complaint.objects.all()
    q = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    if q:
        qs = qs.filter(Q(student_name__icontains=q) | Q(title__icontains=q) | Q(room__icontains=q))
    if status_filter:
        qs = qs.filter(status=status_filter)

    import decimal
    total_dmg = qs.aggregate(Sum('damage_amount'))['damage_amount__sum'] or 0
    pending_dmg = qs.filter(status='Open').aggregate(Sum('damage_amount'))['damage_amount__sum'] or 0
    ctx = {
        'complaints': qs, 'q': q, 'status_filter': status_filter,
        'total_complaints': Complaint.objects.count(),
        'open_count': Complaint.objects.filter(status='Open').count(),
        'total_dmg': total_dmg,
        'pending_dmg': pending_dmg,
        'students': Student.objects.all(),
    }
    return render(request, 'hostel/complaints.html', ctx)


@login_required
def complaint_add(request):
    if request.method == 'POST':
        form = ComplaintForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            if c.student:
                c.student_name = c.student.name
                c.room = c.student.room
                c.hostel = c.student.hostel
            c.save()
            messages.success(request, 'Complaint filed successfully!')
            return redirect('complaint_list')
    else:
        form = ComplaintForm()
    return render(request, 'hostel/complaint_form.html', {'form': form, 'title': 'File Complaint'})


@login_required
def complaint_edit(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == 'POST':
        form = ComplaintForm(request.POST, instance=complaint)
        if form.is_valid():
            c = form.save(commit=False)
            if c.student:
                c.student_name = c.student.name
                c.room = c.student.room
                c.hostel = c.student.hostel
            c.save()
            messages.success(request, 'Complaint updated!')
            return redirect('complaint_list')
    else:
        form = ComplaintForm(instance=complaint)
    return render(request, 'hostel/complaint_form.html', {'form': form, 'title': 'Edit Complaint', 'complaint': complaint})


@login_required
def complaint_delete(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == 'POST':
        complaint.delete()
        messages.success(request, 'Complaint deleted.')
        return redirect('complaint_list')
    return render(request, 'hostel/confirm_delete.html', {'obj': complaint, 'type': 'Complaint'})


@login_required
def update_complaint_status(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == 'POST':
        complaint.status = request.POST.get('status', complaint.status)
        complaint.save()
        messages.success(request, 'Status updated.')
    return redirect('complaint_list')


# ─── LEAVE ─────────────────────────────────────────────────────────────────────
@login_required
def leave_list(request):
    qs = Leave.objects.select_related('student').all()
    status_filter = request.GET.get('status', '')
    if status_filter:
        qs = qs.filter(status=status_filter)

    ctx = {
        'leaves': qs,
        'status_filter': status_filter,
        'pending_count': Leave.objects.filter(status='Pending').count(),
        'approved_count': Leave.objects.filter(status='Approved').count(),
        'students': Student.objects.all(),
    }
    return render(request, 'hostel/leave.html', ctx)


@login_required
def leave_add(request):
    if request.method == 'POST':
        form = LeaveForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Leave application submitted!')
            return redirect('leave_list')
    else:
        form = LeaveForm()
    return render(request, 'hostel/leave_form.html', {'form': form, 'title': 'Apply for Leave'})


@login_required
def leave_update_status(request, pk):
    leave = get_object_or_404(Leave, pk=pk)
    if request.method == 'POST':
        leave.status = request.POST.get('status', leave.status)
        leave.remarks = request.POST.get('remarks', leave.remarks)
        leave.save()
        messages.success(request, 'Leave status updated.')
    return redirect('leave_list')


@login_required
def leave_delete(request, pk):
    leave = get_object_or_404(Leave, pk=pk)
    if request.method == 'POST':
        leave.delete()
        messages.success(request, 'Leave deleted.')
    return redirect('leave_list')


# ─── EXPORT / REPORTS ─────────────────────────────────────────────────────────
@login_required
def export_reports(request):
    students = Student.objects.all()
    hostel_summary = []
    for h in ['Boys Hostel 1', 'Boys Hostel 2', 'Boys Hostel 3', 'Boys Hostel 4']:
        hs = students.filter(hostel=h)
        paid = hs.filter(fees='Paid')
        hostel_summary.append({
            'name': h,
            'total': hs.count(),
            'paid': paid.count(),
            'pending': hs.filter(fees='Pending').count(),
            'collected': paid.aggregate(Sum('fee_amount'))['fee_amount__sum'] or 0,
        })

    categories = ['General', 'OBC', 'SC', 'ST', 'VJNT', 'SBC', 'NT-A', 'NT-B', 'NT-C', 'EWS', 'DT']
    cat_data = []
    total = students.count()
    for cat in categories:
        count = students.filter(category=cat).count()
        if count:
            cat_data.append({'name': cat, 'count': count, 'pct': round(count/total*100) if total else 0})

    complaints = Complaint.objects.all()
    ctx = {
        'hostel_summary': hostel_summary,
        'cat_data': cat_data,
        'total_students': total,
        'complaints': complaints,
        'total_dmg': complaints.aggregate(Sum('damage_amount'))['damage_amount__sum'] or 0,
        'hostels': ['Boys Hostel 1', 'Boys Hostel 2', 'Boys Hostel 3', 'Boys Hostel 4'],
        'categories': categories,
    }
    return render(request, 'hostel/export_reports.html', ctx)


@login_required
def export_students_csv(request):
    hostel_f = request.GET.get('hostel', '')
    cat_f = request.GET.get('category', '')
    fee_f = request.GET.get('fees', '')

    qs = Student.objects.all()
    if hostel_f: qs = qs.filter(hostel=hostel_f)
    if cat_f: qs = qs.filter(category=cat_f)
    if fee_f: qs = qs.filter(fees=fee_f)

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="SRTMU_Hostel_Students.csv"'
    response.write('\ufeff')  # BOM for Excel UTF-8

    writer = csv.writer(response)
    writer.writerow([
        'Student Name', 'Cast', 'Department', 'Adhar Number',
        'Hostel Name', 'Room Number', 'Fees', 'Amount Paid (Rs)', 'Date',
        'Receipt Number', 'Mobile Number', 'Address',
    ])
    for s in qs:
        writer.writerow([
            s.name,
            s.category,
            s.school,
            '	' + str(s.aadhar),
            s.hostel,
            s.room,
            s.fees,
            s.fee_amount,
            s.admission_date,
            s.receipt_number,
            '	' + str(s.phone),
            s.address,
        ])
    return response



@login_required
def export_complaints_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="SRTMU_Hostel_Complaints.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Student', 'Room', 'Hostel', 'Title', 'Type', 'Description', 'Damage Amount', 'Date', 'Priority', 'Status'])
    for c in Complaint.objects.all():
        writer.writerow([c.student_name, c.room, c.hostel, c.title, c.complaint_type, c.description,
                         c.damage_amount, c.damage_date, c.priority, c.status])
    return response

# ─── ACADEMIC YEAR MANAGEMENT ─────────────────────────────────────────────────
@login_required
def academic_year_list(request):
    years = AcademicYear.objects.all()
    form = AcademicYearForm()
    if request.method == 'POST':
        form = AcademicYearForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Academic year created!')
            return redirect('academic_year_list')
    ctx = {
        'years': years,
        'form': form,
    }
    return render(request, 'hostel/academic_year_list.html', ctx)


@login_required
def academic_year_set_current(request, pk):
    year = get_object_or_404(AcademicYear, pk=pk)
    year.is_current = True
    year.save()
    messages.success(request, f'{year.label} set as current academic year.')
    return redirect('academic_year_list')


@login_required
def academic_year_delete(request, pk):
    year = get_object_or_404(AcademicYear, pk=pk)
    if request.method == 'POST':
        if year.students.exists():
            messages.error(request, f'Cannot delete: {year.students.count()} students linked to this year.')
        else:
            year.delete()
            messages.success(request, 'Academic year deleted.')
    return redirect('academic_year_list')


# ─── ROOM ASSIGN FROM GRID ─────────────────────────────────────────────────────
@login_required
@require_POST
def room_assign(request):
    """AJAX: assign a student to a room, or clear a room."""
    student_pk = request.POST.get('student_pk')
    room = request.POST.get('room', '').strip()
    hostel = request.POST.get('hostel', '').strip()

    student = get_object_or_404(Student, pk=student_pk)
    student.room = room
    student.hostel = hostel
    student.save()
    return JsonResponse({'ok': True, 'student': student.name, 'room': room, 'hostel': hostel})


@login_required
def room_students_json(request):
    """Return all students (with rooms) as JSON for the room grid modal."""
    hostel = request.GET.get('hostel', '')
    qs = Student.objects.all()
    if hostel:
        qs = qs.filter(hostel=hostel)
    data = list(qs.values('pk', 'name', 'room', 'hostel', 'course', 'year'))
    return JsonResponse({'students': data})
