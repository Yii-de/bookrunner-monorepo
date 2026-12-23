package com.example.bookrunner.service;

import com.example.bookrunner.dto.response.NotificationResponseDTO;
import com.example.bookrunner.enums.NotificationType;
import com.example.bookrunner.exception.ItemNotFoundException;
import com.example.bookrunner.model.Notification;
import com.example.bookrunner.model.User;
import com.example.bookrunner.repository.NotificationRepository;
import com.example.bookrunner.repository.UserRepository;
import com.example.bookrunner.service.impl.NotificationServiceImpl;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class NotificationServiceImplTest {

    @Mock
    private NotificationRepository notificationRepository;

    @Mock
    private UserRepository userRepository;

    @InjectMocks
    private NotificationServiceImpl notificationService;

    @Test
    void createNotification_savesAndReturnsDTO() {
        User user = User.builder().id(1L).username("alice").build();
        when(userRepository.findById(1L)).thenReturn(Optional.of(user));
        when(notificationRepository.save(any(Notification.class))).thenAnswer(inv -> {
            Notification n = inv.getArgument(0);
            n.setId(10L);
            return n;
        });

        NotificationResponseDTO result = notificationService.createNotification(
                1L, "Đặt hàng thành công", "Đơn ORD-1 đã tạo", NotificationType.ORDER_STATUS
        );

        assertThat(result.getId()).isEqualTo(10L);
        assertThat(result.getTitle()).isEqualTo("Đặt hàng thành công");
        assertThat(result.getType()).isEqualTo(NotificationType.ORDER_STATUS);
        assertThat(result.isRead()).isFalse();
    }

    @Test
    void createNotification_throwsWhenUserMissing() {
        when(userRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> notificationService.createNotification(
                99L, "Title", "Msg", NotificationType.SYSTEM
        )).isInstanceOf(ItemNotFoundException.class);
    }

    @Test
    void markAsRead_updatesUnreadNotification() {
        Notification notification = Notification.builder().id(5L).read(false).build();
        when(notificationRepository.findByIdAndUserId(5L, 1L)).thenReturn(Optional.of(notification));

        notificationService.markAsRead(1L, 5L);

        assertThat(notification.isRead()).isTrue();
        verify(notificationRepository).save(notification);
    }

    @Test
    void markAllAsRead_delegatesToRepository() {
        when(notificationRepository.markAllAsReadByUserId(1L)).thenReturn(3);

        int updated = notificationService.markAllAsRead(1L);

        assertThat(updated).isEqualTo(3);
    }
}
