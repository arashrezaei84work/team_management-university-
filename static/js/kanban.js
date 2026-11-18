document.addEventListener('DOMContentLoaded', () => {
    const taskCards = document.querySelectorAll('.task-card');
    const columns = document.querySelectorAll('.kanban-column');

    let draggedCard = null;
    let sourceList = null;

    // استخراج توکن CSRF از کوکی مرورگر برای ارسال درخواست امن POST به جنگو
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let cookie of cookies) {
                cookie = cookie.trim();
                if (cookie.startsWith(name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // بروزرسانی شمارنده تعداد تسک‌های هر ستون
    function updateColumnCounts() {
        columns.forEach(col => {
            const countBadge = col.querySelector('.task-count');
            const taskCount = col.querySelectorAll('.task-card').length;
            if (countBadge) {
                countBadge.textContent = taskCount;
            }
        });
    }

    // رویدادهای کشیدن روی کارت‌های تسک
    taskCards.forEach(card => {
        card.addEventListener('dragstart', () => {
            draggedCard = card;
            sourceList = card.parentElement;
            setTimeout(() => card.classList.add('dragging'), 0);
        });

        card.addEventListener('dragend', () => {
            card.classList.remove('dragging');
            draggedCard = null;
            sourceList = null;
            columns.forEach(col => col.classList.remove('drag-over'));
        });
    });

    // رویدادهای رها کردن روی ستون‌های کانبان
    columns.forEach(column => {
        column.addEventListener('dragover', (e) => {
            e.preventDefault();
            column.classList.add('drag-over');
        });

        column.addEventListener('dragleave', (e) => {
            if (!column.contains(e.relatedTarget)) {
                column.classList.remove('drag-over');
            }
        });

        column.addEventListener('drop', async (e) => {
            e.preventDefault();
            column.classList.remove('drag-over');

            if (!draggedCard) return;

            const targetList = column.querySelector('.task-list');
            const newStatus = column.dataset.status;
            const taskId = draggedCard.dataset.taskId;

            // اگر کارت در همان ستون قبلی رها شد، نیازی به ارسال درخواست نیست
            if (targetList === sourceList) return;

            const previousList = sourceList;
            const currentCard = draggedCard;

            // جابه‌جایی سریع در رابط کاربری (Optimistic UI)
            targetList.appendChild(currentCard);
            updateColumnCounts();

            try {
                const response = await fetch(`/tasks/update-status/${taskId}/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken'),
                    },
                    body: JSON.stringify({ status: newStatus }),
                });

                const data = await response.json();

                if (response.ok && data.success) {
                    // بروزرسانی آنی نوار پیشرفت کل پروژه
                    const progressText = document.getElementById('project-progress-text');
                    const progressBar = document.getElementById('project-progress-bar');
                    if (progressText && progressBar) {
                        progressText.textContent = `${data.progress}%`;
                        progressBar.style.width = `${data.progress}%`;
                    }
                } else {
                    // در صورت خطای سرور، کارت به ستون قبلی برگردد
                    previousList.appendChild(currentCard);
                    updateColumnCounts();
                    alert(data.error || 'خطا در بروزرسانی وضعیت تسک');
                }
            } catch (error) {
                previousList.appendChild(currentCard);
                updateColumnCounts();
                alert('خطا در برقراری ارتباط با سرور');
            }
        });
    });
});