package com.example.bookrunner.service;

import com.example.bookrunner.dto.response.NotificationResponseDTO;
import com.example.bookrunner.enums.NotificationType;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;

public interface NotificationService {

    NotificationResponseDTO createNotification(Long userId, String title, String message, NotificationType type);

    Page<NotificationResponseDTO> getUserNotifications(Long userId, Pageable pageable);

    long countUnread(Long userId);

    void markAsRead(Long userId, Long notificationId);

    int markAllAsRead(Long userId);
}
