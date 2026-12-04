document.addEventListener('DOMContentLoaded', () => {
    const taskCards = document.querySelectorAll('.task-card');
    const columns = document.querySelectorAll('.kanban-column');

    let draggedCard = null;
    let sourceList = null;

    // استخراج توکن CSRF از کوکی مرورگر برای ارسال درخواست‌های امن POST به جنگو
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

    // ==================== منطق Drag & Drop برد کانبان ====================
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
                    const progressText = document.getElementById('project-progress-text');
                    const progressBar = document.getElementById('project-progress-bar');
                    if (progressText && progressBar) {
                        progressText.textContent = `${data.progress}%`;
                        progressBar.style.width = `${data.progress}%`;
                    }
                } else {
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

    // ==================== منطق مودال جزئیات تسک و کامنت آنی ====================
    let activeTaskId = null;
    let activeTaskData = null;
    const openEditTaskBtn = document.getElementById('openEditTaskBtn');
    const editTaskForm = document.getElementById('editTaskForm');
    const commentsList = document.getElementById('commentsList');
    const commentForm = document.getElementById('commentForm');
    const commentInput = document.getElementById('commentInput');
    const attachmentInput = document.getElementById('detailAttachmentInput');

    function createCommentElement(c) {
        const item = document.createElement('div');
        item.className = `comment-item ${c.is_me ? 'my-comment' : ''}`;

        const avatar = document.createElement('div');
        avatar.className = 'comment-avatar';
        avatar.textContent = c.author_initial;

        const body = document.createElement('div');
        body.className = 'comment-body';

        const header = document.createElement('div');
        header.className = 'comment-header';

        const authorEl = document.createElement('strong');
        authorEl.textContent = c.author;

        const metaGroup = document.createElement('div');
        metaGroup.className = 'comment-meta-group';

        const dateEl = document.createElement('span');
        dateEl.textContent = c.created_at;
        metaGroup.appendChild(dateEl);

        if (c.is_me) {
            const deleteBtn = document.createElement('button');
            deleteBtn.type = 'button';
            deleteBtn.className = 'comment-delete-btn';
            deleteBtn.textContent = 'حذف';
            deleteBtn.addEventListener('click', async () => {
                if (!confirm('آیا از حذف این نظر مطمئن هستید؟')) return;

                try {
                    const response = await fetch(`/tasks/comment/delete/${c.id}/`, {
                        method: 'POST',
                        headers: {
                            'X-CSRFToken': getCookie('csrftoken'),
                        },
                    });
                    const data = await response.json();

                    if (response.ok && data.success) {
                        item.remove();
                        const cardCountEl = document.querySelector(`[data-task-count="${activeTaskId}"]`);
                        if (cardCountEl) {
                            cardCountEl.textContent = `💬 ${data.comments_count}`;
                        }
                        if (commentsList.children.length === 0) {
                            const emptyMsg = document.createElement('p');
                            emptyMsg.className = 'comments-empty-msg';
                            emptyMsg.textContent = 'هنوز نظری ثبت نشده است. اولین نفر باشید!';
                            commentsList.appendChild(emptyMsg);
                        }
                    } else {
                        alert(data.error || 'خطا در حذف نظر');
                    }
                } catch (err) {
                    alert('خطا در برقراری ارتباط با سرور');
                }
            });
            metaGroup.appendChild(deleteBtn);
        }

        const textEl = document.createElement('p');
        textEl.className = 'comment-text';
        textEl.textContent = c.content;

        header.appendChild(authorEl);
        header.appendChild(metaGroup);
        body.appendChild(header);
        body.appendChild(textEl);
        item.appendChild(avatar);
        item.appendChild(body);
        return item;
    }
    function renderAttachment(url, name) {
        const box = document.getElementById('detailAttachmentBox');
        box.innerHTML = '';
        if (url) {
            box.append('📎 فایل پیوست: ');
            const a = document.createElement('a');
            a.href = url;
            a.target = '_blank';
            a.style.cssText = 'color:#818cf8;text-decoration:none;font-weight:600;';
            a.textContent = name;
            box.appendChild(a);
        } else {
            box.textContent = 'فایل پیوستی برای این وظیفه بارگذاری نشده است.';
        }
    }

    async function openTaskDetail(taskId) {
        activeTaskId = taskId;
        try {
            const response = await fetch(`/tasks/detail/${taskId}/`);
            const data = await response.json();

            if (!response.ok || !data.success) {
                alert(data.error || 'خطا در دریافت اطلاعات تسک');
                return;
            }

            const t = data.task;
            activeTaskData = t;
            document.getElementById('detailTitle').textContent = t.title;
            document.getElementById('detailDescription').textContent = t.description;
            document.getElementById('detailStatusBadge').textContent = t.status;
            document.getElementById('detailAssignee').textContent = t.assigned_to;
            document.getElementById('detailCreator').textContent = t.created_by;
            document.getElementById('detailDueDate').textContent = t.due_date;

            const priorityBadge = document.getElementById('detailPriorityBadge');
            priorityBadge.className = `task-priority priority-${t.priority}`;
            priorityBadge.textContent = `اولویت: ${t.priority_display}`;

            renderAttachment(t.attachment_url, t.attachment_name);

            commentsList.innerHTML = '';
            if (t.comments.length === 0) {
                commentsList.innerHTML = '<p style="text-align:center; color: var(--text-muted); font-size: 0.85rem; padding: 14px;">هنوز نظری ثبت نشده است. اولین نفر باشید!</p>';
            } else {
                t.comments.forEach(c => commentsList.appendChild(createCommentElement(c)));
            }

            openModal('taskDetailModal');
            commentsList.scrollTop = commentsList.scrollHeight;
        } catch (err) {
            alert('خطا در ارتباط با سرور');
        }
    }

    // باز کردن مودال با کلیک روی کارت (بدون تداخل با لینک حذف یا فایل پیوست)
    taskCards.forEach(card => {
        card.addEventListener('click', (e) => {
            if (e.target.closest('a') || e.target.closest('button')) return;
            openTaskDetail(card.dataset.taskId);
        });
    });

    // ثبت آنی کامنت بدون رفرش صفحه
    if (commentForm) {
        commentForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const content = commentInput.value.trim();
            if (!content || !activeTaskId) return;

            try {
                const response = await fetch(`/tasks/comment/${activeTaskId}/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken'),
                    },
                    body: JSON.stringify({ content }),
                });

                const data = await response.json();
                if (response.ok && data.success) {
                    if (commentsList.querySelector('p') && !commentsList.querySelector('.comment-item')) {
                        commentsList.innerHTML = '';
                    }
                    commentsList.appendChild(createCommentElement(data.comment));
                    commentsList.scrollTop = commentsList.scrollHeight;
                    commentInput.value = '';

                    const cardCountEl = document.querySelector(`[data-task-count="${activeTaskId}"]`);
                    if (cardCountEl) {
                        cardCountEl.textContent = `💬 ${data.comments_count}`;
                    }
                } else {
                    alert(data.error || 'خطا در ارسال نظر');
                }
            } catch (err) {
                alert('خطا در ارسال نظر به سرور');
            }
        });
    }

    // آپلود زنده فایل پیوست داخل مودال
    if (attachmentInput) {
        attachmentInput.addEventListener('change', async () => {
            if (!attachmentInput.files.length || !activeTaskId) return;

            const formData = new FormData();
            formData.append('attachment', attachmentInput.files[0]);

            try {
                const response = await fetch(`/tasks/attachment/${activeTaskId}/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCookie('csrftoken'),
                    },
                    body: formData,
                });

                const data = await response.json();
                if (response.ok && data.success) {
                    renderAttachment(data.attachment_url, data.attachment_name);
                    attachmentInput.value = '';
                } else {
                    alert(data.error || 'خطا در آپلود فایل');
                }
            } catch (err) {
                alert('خطا در بارگذاری فایل');
            }
        });
    }



    // باز کردن مودال ویرایش تسک با اطلاعات تسک انتخاب‌شده
    if (openEditTaskBtn && editTaskForm) {
        openEditTaskBtn.addEventListener('click', () => {
            if (!activeTaskData) return;

            editTaskForm.action = `/tasks/edit/${activeTaskData.id}/`;
            document.getElementById('editTaskTitle').value = activeTaskData.title || '';
            document.getElementById('editTaskDescription').value = activeTaskData.raw_description || '';
            document.getElementById('editTaskStatus').value = activeTaskData.status_code || 'todo';
            document.getElementById('editTaskPriority').value = activeTaskData.priority || 'medium';
            document.getElementById('editTaskAssignee').value = activeTaskData.assigned_to_id || '';
            document.getElementById('editTaskDueDate').value = activeTaskData.due_date_iso || '';
            document.getElementById('editTaskAttachment').value = '';

            closeModal('taskDetailModal');
            openModal('editTaskModal');
        });
    }
});