with open('backlog/views.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace duplicated user_id logic
text = text.replace("        selected_user = get_object_or_404(User, pk=user_id)\n        user_id = request.POST.get('user_id')\n        if not user_id:\n            messages.error(request, \"Please select a user.\")\n            return redirect('backlog:product_backlog')\n        selected_user = get_object_or_404(User, pk=user_id)", "        selected_user = get_object_or_404(User, pk=user_id)")

# Replace request.user logic
text = text.replace("if sprint.product_owner == request.user:", "if sprint.product_owner == selected_user:")
text = text.replace("sprint.scrum_master = request.user", "sprint.scrum_master = selected_user")
text = text.replace("became the Scrum Master\"", "assigned {selected_user.get_full_name() or selected_user.username} as Scrum Master\"")
text = text.replace("messages.success(request, \"You are now the Scrum Master for this sprint.\")", "messages.success(request, f\"{selected_user.get_full_name() or selected_user.username} is now the Scrum Master.\")")

text = text.replace("if sprint.scrum_master == request.user:", "if sprint.scrum_master == selected_user:")
text = text.replace("sprint.product_owner = request.user", "sprint.product_owner = selected_user")
text = text.replace("became the Product Owner\"", "assigned {selected_user.get_full_name() or selected_user.username} as Product Owner\"")
text = text.replace("messages.success(request, \"You are now the Product Owner for this sprint.\")", "messages.success(request, f\"{selected_user.get_full_name() or selected_user.username} is now the Product Owner.\")")

with open('backlog/views.py', 'w', encoding='utf-8') as f:
    f.write(text)
