import api from './axios';

export const notificationApi = {
  getNotifications: async (page = 0, size = 10) => {
    const response = await api.get('/notifications', { params: { page, size } });
    return response.data?.data || response.data;
  },

  getUnreadCount: async () => {
    const response = await api.get('/notifications/unread-count');
    const data = response.data?.data || response.data;
    return data?.unreadCount ?? 0;
  },

  markAsRead: async (id) => {
    const response = await api.patch(`/notifications/${id}/read`);
    return response.data;
  },

  markAllAsRead: async () => {
    const response = await api.patch('/notifications/read-all');
    return response.data;
  },
};
