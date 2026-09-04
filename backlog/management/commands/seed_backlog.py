from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from backlog.models import Tag, Sprint, Task


class Command(BaseCommand):
    help = 'Seeds 5 sample mockup tasks with consistent Task N: <Title> format'

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding sample data for AgileFlow...")

        # 1. Create User accounts for all 5 Team Members
        user_chloe, _ = User.objects.get_or_create(
            username='chloe',
            defaults={
                'first_name': 'Chloe',
                'last_name': 'Lai Phui Yan',
                'email': 'clai0045@student.monash.edu'
            }
        )
        user_hiromu, _ = User.objects.get_or_create(
            username='hiromu',
            defaults={
                'first_name': 'Hiromu',
                'last_name': 'Tao',
                'email': 'htao0001@student.monash.edu'
            }
        )
        user_ethan, _ = User.objects.get_or_create(
            username='ethan',
            defaults={
                'first_name': 'Ethan',
                'last_name': 'Tiang Yong Xuan',
                'email': 'etia0001@student.monash.edu'
            }
        )
        user_siddharth, _ = User.objects.get_or_create(
            username='siddharth',
            defaults={
                'first_name': 'Siddharth',
                'last_name': 'Mahendran',
                'email': 'smah0001@student.monash.edu'
            }
        )
        user_yaoxing, _ = User.objects.get_or_create(
            username='yaoxing',
            defaults={
                'first_name': 'Li',
                'last_name': 'YaoXing',
                'email': 'lyao0001@student.monash.edu'
            }
        )

        # 2. Create Tags
        tags_data = [
            'UI', 'UX', 'Front-end', 'Back-end', 'API', 'Database', 'Testing', 'Framework'
        ]
        tag_objs = {}
        for tag_name in tags_data:
            t, _ = Tag.objects.get_or_create(name=tag_name)
            tag_objs[tag_name] = t

        # 3. Create Sprints matching mockup
        sprint1, _ = Sprint.objects.get_or_create(name='Sprint 1', defaults={'status': 'completed', 'goal': 'Project Inception & Planning'})
        sprint2, _ = Sprint.objects.get_or_create(name='Sprint 2', defaults={'status': 'completed', 'goal': 'Architecture & Spikes'})
        sprint3, _ = Sprint.objects.get_or_create(name='Sprint 3', defaults={'status': 'active', 'goal': 'Sprint 1 Walking Skeleton'})

        # 4. Clear existing tasks and seed 5 consistent mock tasks
        Task.objects.all().delete()

        # Task 1
        task1 = Task.objects.create(
            title='Task 1: Design UI/UX Wireframes',
            description='Design user interface wireframes and validate interaction flows.',
            acceptance_criteria='Wireframe layouts approved for desktop and mobile.',
            item_type='story',
            priority='low',
            story_points=3,
            stage='development',
            status='in_progress',
            assignee=user_chloe,
            sprint=sprint3,
        )
        task1.tags.set([tag_objs['UI'], tag_objs['UX']])

        # Task 2
        task2 = Task.objects.create(
            title='Task 2: Implement User Authentication',
            description='Implement authentication login screen and session validation.',
            acceptance_criteria='Valid credentials log in successfully and redirect to backlog.',
            item_type='story',
            priority='urgent',
            story_points=10,
            stage='development',
            status='not_started',
            assignee=user_hiromu,
            sprint=sprint3,
        )
        task2.tags.set([tag_objs['Front-end']])

        # Task 3
        task3 = Task.objects.create(
            title='Task 3: Configure Database Storage',
            description='Set up PostgreSQL relational models and verify connection handling.',
            acceptance_criteria='Migrations apply cleanly and models pass relational checks.',
            item_type='story',
            priority='important',
            story_points=5,
            stage='planning',
            status='not_started',
            assignee=user_ethan,
        )
        task3.tags.set([tag_objs['Database'], tag_objs['Back-end']])

        # Task 4
        task4 = Task.objects.create(
            title='Task 4: Build REST API Endpoints',
            description='Create endpoint to retrieve filtered backlog items and aggregate metrics.',
            acceptance_criteria='Returns JSON response with status 200 and accurate counts.',
            item_type='story',
            priority='medium',
            story_points=2,
            stage='development',
            status='not_started',
            assignee=user_siddharth,
        )
        task4.tags.set([tag_objs['API'], tag_objs['Back-end']])

        # Task 5
        task5 = Task.objects.create(
            title='Task 5: Fix Sprint Date Validation',
            description='Ensure sprint start date is always before end date.',
            acceptance_criteria='Displays validation error message if end date is earlier.',
            item_type='bug',
            priority='low',
            story_points=1,
            stage='testing',
            status='not_started',
            assignee=user_yaoxing,
        )
        task5.tags.set([tag_objs['Testing']])

        self.stdout.write(self.style.SUCCESS("Successfully seeded 5 sample mock tasks with consistent 'Task N: Title' format!"))
