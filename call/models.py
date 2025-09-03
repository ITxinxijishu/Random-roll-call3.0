from call.file_utils import FileDB
from datetime import datetime

class Class:
    def __init__(self, id=None, name=None, created_at=None):
        self.id = id
        self.name = name
        self.created_at = created_at

    @classmethod
    def get(cls, **kwargs):
        data = FileDB.get_one('classes.json', **kwargs)
        if data:
            return cls(**data)
        return None

    @classmethod
    def all(cls):
        data_list = FileDB.all('classes.json')
        return [cls(**data) for data in data_list]

    @classmethod
    def filter(cls, **kwargs):
        data_list = FileDB.filter('classes.json', **kwargs)
        return [cls(**data) for data in data_list]

    def save(self):
        if self.id:
            return FileDB.update('classes.json', self.id, {
                'name': self.name,
                'created_at': self.created_at
            })
        else:
            new_id = FileDB.add('classes.json', {
                'name': self.name,
                'created_at': self.created_at
            })
            if new_id:
                self.id = new_id
                return True
            return False

    def delete(self):
        if self.id:
            return FileDB.delete('classes.json', self.id)
        return False

class Student:
    def __init__(self, id=None, name=None, class_name=None, created_at=None):
        self.id = id
        self.name = name
        self.class_name = class_name
        self.created_at = created_at

    @classmethod
    def get(cls, **kwargs):
        data = FileDB.get_one('students.json', **kwargs)
        if data:
            return cls(**data)
        return None

    @classmethod
    def all(cls):
        data_list = FileDB.all('students.json')
        return [cls(**data) for data in data_list]

    @classmethod
    def filter(cls, **kwargs):
        data_list = FileDB.filter('students.json', **kwargs)
        return [cls(**data) for data in data_list]

    def save(self):
        if self.id:
            return FileDB.update('students.json', self.id, {
                'name': self.name,
                'class_name': self.class_name,
                'created_at': self.created_at
            })
        else:
            new_id = FileDB.add('students.json', {
                'name': self.name,
                'class_name': self.class_name,
                'created_at': datetime.now().isoformat()
            })
            if new_id:
                self.id = new_id
                return True
            return False

    def delete(self):
        if self.id:
            return FileDB.delete('students.json', self.id)
        return False

class Course:
    def __init__(self, id=None, name=None, teacher=None, classroom=None, credits=None, description=None, created_at=None):
        self.id = id
        self.name = name
        self.teacher = teacher
        self.classroom = classroom
        self.credits = credits
        self.description = description
        self.created_at = created_at

    @classmethod
    def get(cls, **kwargs):
        data = FileDB.get_one('courses.json', **kwargs)
        if data:
            return cls(**data)
        return None

    @classmethod
    def all(cls):
        data_list = FileDB.all('courses.json')
        return [cls(**data) for data in data_list]

    @classmethod
    def filter(cls, **kwargs):
        data_list = FileDB.filter('courses.json', **kwargs)
        return [cls(**data) for data in data_list]

    def save(self):
        if self.id:
            return FileDB.update('courses.json', self.id, {
                'name': self.name,
                'teacher': self.teacher,
                'classroom': self.classroom,
                'credits': self.credits,
                'description': self.description,
                'created_at': self.created_at
            })
        else:
            new_id = FileDB.add('courses.json', {
                'name': self.name,
                'teacher': self.teacher,
                'classroom': self.classroom,
                'credits': self.credits,
                'description': self.description,
                'created_at': datetime.now().isoformat()
            })
            if new_id:
                self.id = new_id
                return True
            return False

    def delete(self):
        if self.id:
            return FileDB.delete('courses.json', self.id)
        return False

class Schedule:
    DAY_CHOICES = [
        (1, "周一"),
        (2, "周二"),
        (3, "周三"),
        (4, "周四"),
        (5, "周五"),
        (6, "周六"),
        (7, "周日"),
    ]

    def __init__(self, id=None, class_name=None, course_id=None, day_of_week=None, start_section=None, end_section=None, start_date=None, end_date=None, created_at=None):
        self.id = id
        self.class_name = class_name
        self.course_id = course_id
        self.day_of_week = day_of_week
        self.start_section = start_section
        self.end_section = end_section
        self.start_date = start_date
        self.end_date = end_date
        self.created_at = created_at

    @classmethod
    def get(cls, **kwargs):
        data = FileDB.get_one('schedules.json', **kwargs)
        if data:
            return cls(**data)
        return None

    @classmethod
    def all(cls):
        data_list = FileDB.all('schedules.json')
        return [cls(**data) for data in data_list]

    @classmethod
    def filter(cls, **kwargs):
        data_list = FileDB.filter('schedules.json', **kwargs)
        return [cls(**data) for data in data_list]

    def save(self):
        if self.id:
            return FileDB.update('schedules.json', self.id, {
                'class_name': self.class_name,
                'course_id': self.course_id,
                'day_of_week': self.day_of_week,
                'start_section': self.start_section,
                'end_section': self.end_section,
                'start_date': self.start_date,
                'end_date': self.end_date,
                'created_at': self.created_at
            })
        else:
            new_id = FileDB.add('schedules.json', {
                'class_name': self.class_name,
                'course_id': self.course_id,
                'day_of_week': self.day_of_week,
                'start_section': self.start_section,
                'end_section': self.end_section,
                'start_date': self.start_date,
                'end_date': self.end_date,
                'created_at': datetime.now().isoformat()
            })
            if new_id:
                self.id = new_id
                return True
            return False

    def delete(self):
        if self.id:
            return FileDB.delete('schedules.json', self.id)
        return False

    def get_day_of_week_display(self):
        for day, display in self.DAY_CHOICES:
            if day == self.day_of_week:
                return display
        return str(self.day_of_week)

class Attendance:
    def __init__(self, id=None, student_name=None, class_name=None, timestamp=None):
        self.id = id
        self.student_name = student_name
        self.class_name = class_name
        self.timestamp = timestamp

    @classmethod
    def get(cls, **kwargs):
        data = FileDB.get_one('attendances.json', **kwargs)
        if data:
            return cls(**data)
        return None

    @classmethod
    def all(cls):
        data_list = FileDB.all('attendances.json')
        return [cls(id=data.get('id'), student_name=data.get('student_name'), class_name=data.get('class_name'), timestamp=data.get('timestamp')) for data in data_list]

    @classmethod
    def filter(cls, **kwargs):
        data_list = FileDB.filter('attendances.json',** kwargs)
        return [cls(id=data.get('id'), student_name=data.get('student_name'), class_name=data.get('class_name'), timestamp=data.get('timestamp')) for data in data_list]

    def save(self):
        if self.id:
            return FileDB.update('attendances.json', self.id, {
                'student_name': self.student_name,
                'class_name': self.class_name,
                'timestamp': self.timestamp
            })
        else:
            new_id = FileDB.add('attendances.json', {
                'student_name': self.student_name,
                'class_name': self.class_name,
                'timestamp': self.timestamp
            })
            if new_id:
                self.id = new_id
                return True
            return False

    def delete(self):
        if self.id:
            return FileDB.delete('attendances.json', self.id)
        return False

    def __str__(self):
        return f"{self.class_name} - {self.student_name} ({self.timestamp})"