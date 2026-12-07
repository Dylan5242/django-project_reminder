"""
Вспомогательные примеси (mixins) для классовых представлений (CBV) приложения Reminder.
Выделяют повторяющиеся операции: формирование заголовков страниц, настройку
постраничного вывода, сохранение GET-параметров фильтрации и сборку контекста.
"""


class DataMixin:
    """
    Примесь для классовых представлений (ListView, DetailView, CreateView,
    UpdateView, TemplateView). Устраняет дублирование логики формирования
    заголовков, пагинации и контекста шаблона.
    """

    title = None
    button_text = None
    paginate_by = 4

    def get_user_context(self, **kwargs):
        """Формирует общий словарь контекста для шаблонов проекта."""
        context = kwargs

        if "title" not in context and self.title is not None:
            context["title"] = self.title

        if "button_text" not in context and self.button_text is not None:
            context["button_text"] = self.button_text

        paginator = context.get("paginator")
        if paginator is not None and "total_count" not in context:
            context["total_count"] = paginator.count

        if hasattr(self, "request") and self.request is not None:
            query_dict = self.request.GET.copy()
            query_dict.pop("page", None)
            context["query_params"] = query_dict.urlencode()

        return context

    def get_context_data(self, **kwargs):
        """Автоматически обогащает контекст базового CBV данными из get_user_context."""
        context = super().get_context_data(**kwargs)
        return self.get_user_context(**context)
