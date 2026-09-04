from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from backlog.models import Tag, Sprint, Task


class Command(BaseCommand):
    help = 'Seeds sample data for AgileFlow matching the Sprint 1 Jira Backlog for all 5 team members'

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding sample data for AgileFlow...")

        # 1. Create User accounts for all 5 Team Members (Project Pulse)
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

        # 4. Tasks for all 5 Team Members (matching Jira Sprint 1 & wireframe)
        
        # Chloe Lai (Product Owner)
        t1, _ = Task.objects.get_or_create(
            title='Task 1',
            defaults={
                'description': 'View Product Backlog items with tags and priority indicators.',
                'acceptance_criteria': 'Backlog list displays correctly with sprint sidebar and filters.',
                'item_type': 'story',
                'priority': 'low',
                'story_points': 3,
                'stage': 'development',
                'status': 'in_progress',
                'assignee': user_chloe,
                'sprint': sprint3,
            }
        )
        t1.tags.set([tag_objs['UI'], tag_objs['UX']])

        t2, _ = Task.objects.get_or_create(
            title='Task 2',
            defaults={
                'description': 'Create new Product Backlog item modal and validation.',
                'acceptance_criteria': 'New task persists in database with tags and story points.',
                'item_type': 'story',
                'priority': 'urgent',
                'story_points': 10,
                'stage': 'development',
                'status': 'in_progress',
                'assignee': user_chloe,
                'sprint': sprint3,
            }
        )
        t2.tags.set([tag_objs['Front-end']])

        # Hiromu Tao (Lead Developer)
        t3, _ = Task.objects.get_or_create(
            title='US-05: Edit Product Backlog Task Details',
            defaults={
                'description': 'Allow users to edit existing task details, stage, and priority.',
                'acceptance_criteria': 'Edits are validated and saved to PostgreSQL.',
                'item_type': 'story',
                'priority': 'important',
                'story_points': 3,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_hiromu,
            }
        )
        t3.tags.set([tag_objs['Back-end'], tag_objs['API']])

        t4, _ = Task.objects.get_or_create(
            title='US-06: Soft Delete and Recover Backlog Task',
            defaults={
                'description': 'Support soft-deleting tasks with admin-only recovery option.',
                'acceptance_criteria': 'Deleted tasks hidden from member view but recoverable by admin.',
                'item_type': 'bug',
                'priority': 'medium',
                'story_points': 2,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_hiromu,
            }
        )
        t4.tags.set([tag_objs['Back-end'], tag_objs['Testing']])

        # Siddharth Mahendran (UI/UX Lead)
        t5, _ = Task.objects.get_or_create(
            title='US-07: Filter Backlog Tasks by Multiple Tags',
            defaults={
                'description': 'Implement multi-tag filtering dropdown in backlog view.',
                'acceptance_criteria': 'Selecting multiple tags filters backlog list dynamically.',
                'item_type': 'story',
                'priority': 'important',
                'story_points': 3,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_siddharth,
            }
        )
        t5.tags.set([tag_objs['UI'], tag_objs['Front-end']])

        t6, _ = Task.objects.get_or_create(
            title='US-08: Sort Backlog Tasks by Priority and Date',
            defaults={
                'description': 'Implement priority order (Urgent to Low) and timestamp sorting.',
                'acceptance_criteria': 'Backlog items reorder based on selected sort dropdown.',
                'item_type': 'story',
                'priority': 'medium',
                'story_points': 2,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_siddharth,
            }
        )
        t6.tags.set([tag_objs['UI'], tag_objs['UX']])

        # Ethan Tiang (Scrum Master)
        t7, _ = Task.objects.get_or_create(
            title='US-09: Toggle Backlog Card and List Views',
            defaults={
                'description': 'Provide seamless switcher between tabular list and card grid.',
                'acceptance_criteria': 'Clicking toggle switches view without page reload.',
                'item_type': 'story',
                'priority': 'important',
                'story_points': 3,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_ethan,
            }
        )
        t7.tags.set([tag_objs['Front-end'], tag_objs['UI']])

        t8, _ = Task.objects.get_or_create(
            title='US-10: Audit Log & Task History Tracking',
            defaults={
                'description': 'Track field changes, user author, timestamp, old and new values.',
                'acceptance_criteria': 'Every task modification generates a persistent history entry.',
                'item_type': 'story',
                'priority': 'urgent',
                'story_points': 5,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_ethan,
            }
        )
        t8.tags.set([tag_objs['Database'], tag_objs['Back-end']])

        # Li YaoXing (QA & DevOps Lead)
        t9, _ = Task.objects.get_or_create(
            title='US-01: User Login & Session Authentication',
            defaults={
                'description': 'Implement login view supporting Admin and Team Member roles.',
                'acceptance_criteria': 'Valid credentials authenticate user, invalid show feedback.',
                'item_type': 'story',
                'priority': 'medium',
                'story_points': 3,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_yaoxing,
            }
        )
        t9.tags.set([tag_objs['Back-end'], tag_objs['Testing']])

        t10, _ = Task.objects.get_or_create(
            title='US-02: User Logout and Session Invalidation',
            defaults={
                'description': 'Securely clear user session and redirect to login.',
                'acceptance_criteria': 'User session terminated cleanly upon logout click.',
                'item_type': 'story',
                'priority': 'low',
                'story_points': 1,
                'stage': 'planning',
                'status': 'not_started',
                'assignee': user_yaoxing,
            }
        )
        t10.tags.set([tag_objs['Back-end'], tag_objs['Testing']])

        self.stdout.write(self.style.SUCCESS("Successfully seeded sample AgileFlow backlog data for all 5 team members!"))
