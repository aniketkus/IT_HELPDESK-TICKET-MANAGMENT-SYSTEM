// IT Helpdesk Frontend Client

const API_BASE = '/api';

// Application State
let state = {
  page: 1,
  pageSize: 10,
  totalPages: 1,
  total: 0,
  statusFilter: '',
  priorityFilter: '',
  searchQuery: '',
  activeTicketId: null,
};

// DOM Elements
const ticketsTableBody = document.getElementById('tickets-table-body');
const searchInput = document.getElementById('search-input');
const filterStatus = document.getElementById('filter-status');
const filterPriority = document.getElementById('filter-priority');
const btnRefresh = document.getElementById('btn-refresh');
const btnPrevPage = document.getElementById('btn-prev-page');
const btnNextPage = document.getElementById('btn-next-page');
const pageInfo = document.getElementById('page-info');
const currentPageBadge = document.getElementById('current-page-badge');

// Stats Elements
const statTotal = document.getElementById('stat-total');
const statOpen = document.getElementById('stat-open');
const statUrgent = document.getElementById('stat-urgent');
const statResolved = document.getElementById('stat-resolved');

// Create Modal Elements
const createModal = document.getElementById('create-modal');
const btnOpenCreateModal = document.getElementById('btn-open-create-modal');
const btnCloseCreateModal = document.getElementById('btn-close-create-modal');
const btnCancelCreate = document.getElementById('btn-cancel-create');
const createTicketForm = document.getElementById('create-ticket-form');

// Detail Modal Elements
const detailModal = document.getElementById('detail-modal');
const btnCloseDetailModal = document.getElementById('btn-close-detail-modal');
const detailId = document.getElementById('detail-id');
const detailTitle = document.getElementById('detail-title');
const detailDescription = document.getElementById('detail-description');
const detailRequester = document.getElementById('detail-requester');
const detailCategory = document.getElementById('detail-category');
const detailCreated = document.getElementById('detail-created');
const detailUpdated = document.getElementById('detail-updated');
const detailBadgePriority = document.getElementById('detail-badge-priority');
const detailBadgeStatus = document.getElementById('detail-badge-status');
const detailUpdateStatus = document.getElementById('detail-update-status');
const detailResolutionNotes = document.getElementById('detail-resolution-notes');
const groupResolutionNotes = document.getElementById('group-resolution-notes');
const btnSaveStatus = document.getElementById('btn-save-status');
const detailAssigneeInput = document.getElementById('detail-assignee-input');
const btnSaveAssignee = document.getElementById('btn-save-assignee');
const commentsList = document.getElementById('comments-list');
const commentCount = document.getElementById('comment-count');
const addCommentForm = document.getElementById('add-comment-form');
const activityTimeline = document.getElementById('activity-timeline');
const tabBtnComments = document.getElementById('tab-btn-comments');
const tabBtnActivity = document.getElementById('tab-btn-activity');
const tabComments = document.getElementById('tab-comments');
const tabActivity = document.getElementById('tab-activity');

// Fetch Dashboard Stats
async function fetchStats() {
  try {
    const res = await fetch(`${API_BASE}/dashboard`);
    if (!res.ok) throw new Error('Failed to fetch stats');
    const data = await res.json();

    statTotal.textContent = data.total_tickets || 0;
    const openCount = (data.by_status?.['Open'] || 0) + (data.by_status?.['In Progress'] || 0);
    statOpen.textContent = openCount;
    statUrgent.textContent = data.high_priority_open || 0;
    statResolved.textContent = data.resolved_tickets || 0;
  } catch (err) {
    console.error('Error loading stats:', err);
  }
}

// Fetch Tickets with Filters & Pagination
async function fetchTickets() {
  ticketsTableBody.innerHTML = `
    <tr>
      <td colspan="8" class="text-center loading-state" style="padding: 24px;">
        <i class="fa-solid fa-spinner fa-spin"></i> Loading tickets...
      </td>
    </tr>
  `;

  try {
    const params = new URLSearchParams({
      page: state.page,
      page_size: state.pageSize,
      sort_by: 'created_at',
      order: 'desc',
    });

    if (state.statusFilter) params.append('status', state.statusFilter);
    if (state.priorityFilter) params.append('priority', state.priorityFilter);
    if (state.searchQuery.trim()) params.append('search', state.searchQuery.trim());

    const res = await fetch(`${API_BASE}/tickets?${params.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch tickets');
    const data = await res.json();

    state.total = data.total;
    state.totalPages = data.total_pages;
    renderTickets(data.items);
    updatePaginationUI();
  } catch (err) {
    console.error('Error fetching tickets:', err);
    ticketsTableBody.innerHTML = `
      <tr>
        <td colspan="8" class="text-center text-muted" style="padding: 24px; color: #dc2626;">
          <i class="fa-solid fa-triangle-exclamation"></i> Error loading tickets. Is the backend running?
        </td>
      </tr>
    `;
  }
}

// Render Tickets Table
function renderTickets(tickets) {
  if (!tickets || tickets.length === 0) {
    ticketsTableBody.innerHTML = `
      <tr>
        <td colspan="8" class="text-center text-muted" style="padding: 36px;">
          <i class="fa-solid fa-folder-open" style="font-size: 24px; margin-bottom: 8px; display: block;"></i>
          No tickets found. Create your first support ticket!
        </td>
      </tr>
    `;
    return;
  }

  ticketsTableBody.innerHTML = tickets.map(ticket => `
    <tr>
      <td><strong>#${ticket.id}</strong></td>
      <td>
        <a class="ticket-title-link" onclick="openDetailModal(${ticket.id})">${escapeHtml(ticket.title)}</a>
        <span class="ticket-cat-sub">${escapeHtml(ticket.category || 'General')}</span>
      </td>
      <td><span class="badge badge-${ticket.priority.toLowerCase()}">${ticket.priority}</span></td>
      <td><span class="badge badge-${ticket.status.toLowerCase().replace(' ', '')}">${ticket.status}</span></td>
      <td>${escapeHtml(ticket.requester)}</td>
      <td>${ticket.assigned_to ? escapeHtml(ticket.assigned_to) : '<span class="text-muted">Unassigned</span>'}</td>
      <td>${formatDate(ticket.created_at)}</td>
      <td>
        <div class="action-buttons">
          <button class="icon-btn" title="View & Edit" onclick="openDetailModal(${ticket.id})">
            <i class="fa-solid fa-eye"></i>
          </button>
          <button class="icon-btn icon-btn-danger" title="Delete Ticket" onclick="deleteTicket(${ticket.id})">
            <i class="fa-solid fa-trash"></i>
          </button>
        </div>
      </td>
    </tr>
  `).join('');
}

// Update Pagination Bar
function updatePaginationUI() {
  pageInfo.textContent = `Showing ${state.total === 0 ? 0 : (state.page - 1) * state.pageSize + 1} - ${Math.min(state.page * state.pageSize, state.total)} of ${state.total} tickets`;
  currentPageBadge.textContent = `Page ${state.page} of ${state.totalPages || 1}`;
  btnPrevPage.disabled = state.page <= 1;
  btnNextPage.disabled = state.page >= state.totalPages;
}

// Open Detailed View
window.openDetailModal = async function(ticketId) {
  state.activeTicketId = ticketId;
  try {
    const res = await fetch(`${API_BASE}/tickets/${ticketId}`);
    if (!res.ok) throw new Error('Failed to load ticket details');
    const ticket = await res.json();

    detailId.textContent = ticket.id;
    detailTitle.textContent = ticket.title;
    detailDescription.textContent = ticket.description;
    detailRequester.textContent = ticket.requester;
    detailCategory.textContent = ticket.category;
    detailCreated.textContent = formatDate(ticket.created_at);
    detailUpdated.textContent = formatDate(ticket.updated_at);

    detailBadgePriority.textContent = ticket.priority;
    detailBadgePriority.className = `badge badge-${ticket.priority.toLowerCase()}`;

    detailBadgeStatus.textContent = ticket.status;
    detailBadgeStatus.className = `badge badge-${ticket.status.toLowerCase().replace(' ', '')}`;

    detailUpdateStatus.value = ticket.status;
    detailResolutionNotes.value = ticket.resolution_notes || '';
    toggleResolutionNotesField();

    detailAssigneeInput.value = ticket.assigned_to || '';

    // Render Comments
    renderComments(ticket.comments || []);
    renderActivity(ticket.activity_logs || []);

    detailModal.classList.add('active');
  } catch (err) {
    alert('Error loading ticket details: ' + err.message);
  }
};

// Render Comments
function renderComments(comments) {
  commentCount.textContent = comments.length;
  if (comments.length === 0) {
    commentsList.innerHTML = '<p class="text-muted">No comments yet.</p>';
    return;
  }

  commentsList.innerHTML = comments.map(c => `
    <div class="comment-card">
      <div class="comment-header">
        <span class="comment-author">${escapeHtml(c.author)}</span>
        <span class="comment-time">${formatDate(c.created_at)}</span>
      </div>
      <p>${escapeHtml(c.content)}</p>
    </div>
  `).join('');
  commentsList.scrollTop = commentsList.scrollHeight;
}

// Render Activity Log
function renderActivity(logs) {
  if (logs.length === 0) {
    activityTimeline.innerHTML = '<p class="text-muted">No activity recorded.</p>';
    return;
  }

  activityTimeline.innerHTML = logs.map(a => `
    <div class="activity-item">
      <div><strong>${escapeHtml(a.performed_by)}</strong>: ${formatAction(a)}</div>
      <div class="activity-time">${formatDate(a.created_at)}</div>
    </div>
  `).join('');
}

function formatAction(a) {
  if (a.action === 'created') return 'Created ticket';
  if (a.action === 'status_updated') return `Changed status from <em>${escapeHtml(a.old_value || '')}</em> to <strong>${escapeHtml(a.new_value || '')}</strong>`;
  if (a.action === 'assigned') return `Assigned to <strong>${escapeHtml(a.new_value || 'Unassigned')}</strong>`;
  if (a.action === 'comment_added') return `Added comment: "${escapeHtml(a.new_value || '')}"`;
  return `Updated ${escapeHtml(a.field_name || '')}`;
}

// Save Status Transition
btnSaveStatus.addEventListener('click', async () => {
  if (!state.activeTicketId) return;
  const newStatus = detailUpdateStatus.value;
  const notes = detailResolutionNotes.value;

  try {
    const res = await fetch(`${API_BASE}/tickets/${state.activeTicketId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        status: newStatus,
        resolution_notes: notes || null,
        updated_by: 'Staff UI',
      }),
    });
    if (!res.ok) throw new Error('Failed to update status');
    await openDetailModal(state.activeTicketId);
    fetchTickets();
    fetchStats();
  } catch (err) {
    alert('Error updating status: ' + err.message);
  }
});

// Save Assignee
btnSaveAssignee.addEventListener('click', async () => {
  if (!state.activeTicketId) return;
  const newAssignee = detailAssigneeInput.value.trim() || null;

  try {
    const res = await fetch(`${API_BASE}/tickets/${state.activeTicketId}/assign`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        assigned_to: newAssignee,
        assigned_by: 'Staff UI',
      }),
    });
    if (!res.ok) throw new Error('Failed to reassign ticket');
    await openDetailModal(state.activeTicketId);
    fetchTickets();
    fetchStats();
  } catch (err) {
    alert('Error assigning ticket: ' + err.message);
  }
});

// Post Comment
addCommentForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!state.activeTicketId) return;

  const author = document.getElementById('comment-author').value.trim();
  const content = document.getElementById('comment-content').value.trim();

  try {
    const res = await fetch(`${API_BASE}/tickets/${state.activeTicketId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ author, content }),
    });
    if (!res.ok) throw new Error('Failed to post comment');
    document.getElementById('comment-content').value = '';
    await openDetailModal(state.activeTicketId);
  } catch (err) {
    alert('Error posting comment: ' + err.message);
  }
});

// Delete Ticket
window.deleteTicket = async function(ticketId) {
  if (!confirm(`Are you sure you want to delete ticket #${ticketId}?`)) return;

  try {
    const res = await fetch(`${API_BASE}/tickets/${ticketId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete ticket');
    fetchTickets();
    fetchStats();
  } catch (err) {
    alert('Error deleting ticket: ' + err.message);
  }
};

// Create Ticket Form Submission
createTicketForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = {
    title: document.getElementById('create-title').value.trim(),
    description: document.getElementById('create-desc').value.trim(),
    priority: document.getElementById('create-priority').value,
    category: document.getElementById('create-category').value.trim() || 'General',
    requester: document.getElementById('create-requester').value.trim(),
    assigned_to: document.getElementById('create-assignee').value.trim() || null,
  };

  try {
    const res = await fetch(`${API_BASE}/tickets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || 'Validation error');
    }
    createModal.classList.remove('active');
    createTicketForm.reset();
    fetchTickets();
    fetchStats();
  } catch (err) {
    alert('Error creating ticket: ' + err.message);
  }
});

// Helpers & Event Listeners
function toggleResolutionNotesField() {
  const val = detailUpdateStatus.value;
  groupResolutionNotes.style.display = (val === 'Resolved' || val === 'Closed') ? 'block' : 'none';
}
detailUpdateStatus.addEventListener('change', toggleResolutionNotesField);

// Search & Filter listeners
let debounceTimeout;
searchInput.addEventListener('input', (e) => {
  clearTimeout(debounceTimeout);
  debounceTimeout = setTimeout(() => {
    state.searchQuery = e.target.value;
    state.page = 1;
    fetchTickets();
  }, 300);
});

filterStatus.addEventListener('change', (e) => {
  state.statusFilter = e.target.value;
  state.page = 1;
  fetchTickets();
});

filterPriority.addEventListener('change', (e) => {
  state.priorityFilter = e.target.value;
  state.page = 1;
  fetchTickets();
});

btnRefresh.addEventListener('click', () => {
  fetchTickets();
  fetchStats();
});

// Pagination Buttons
btnPrevPage.addEventListener('click', () => {
  if (state.page > 1) {
    state.page--;
    fetchTickets();
  }
});

btnNextPage.addEventListener('click', () => {
  if (state.page < state.totalPages) {
    state.page++;
    fetchTickets();
  }
});

// Tabs Switching
tabBtnComments.addEventListener('click', () => {
  tabBtnComments.classList.add('active');
  tabBtnActivity.classList.remove('active');
  tabComments.classList.add('active');
  tabActivity.classList.remove('active');
});

tabBtnActivity.addEventListener('click', () => {
  tabBtnActivity.classList.add('active');
  tabBtnComments.classList.remove('active');
  tabActivity.classList.add('active');
  tabComments.classList.remove('active');
});

// Modals Open/Close
btnOpenCreateModal.addEventListener('click', () => createModal.classList.add('active'));
btnCloseCreateModal.addEventListener('click', () => createModal.classList.remove('active'));
btnCancelCreate.addEventListener('click', () => createModal.classList.remove('active'));
btnCloseDetailModal.addEventListener('click', () => detailModal.classList.remove('active'));

window.addEventListener('click', (e) => {
  if (e.target === createModal) createModal.classList.remove('active');
  if (e.target === detailModal) detailModal.classList.remove('active');
});

// Utilities
function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function formatDate(isoStr) {
  if (!isoStr) return '-';
  const d = new Date(isoStr);
  return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Initial Load
fetchStats();
fetchTickets();
