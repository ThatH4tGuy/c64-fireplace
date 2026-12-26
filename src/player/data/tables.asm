; ============================================================================
;  Tables
; ============================================================================

; ---- for buffer A and B
!ifdef PRG {
buffer_vic_bank         !byte 3, 0      ; $0000 and $c000
buffer_vic_memory       !byte $18, $38
} else {
buffer_vic_bank         !byte 3, 2      ; $0000 and $4000
buffer_vic_memory       !byte $18, $78
}

; ---- sparks
drift_values            !byte -1, 0, 0, 1
pixel_masks             !byte %11000000, %00110000, %00001100, %00000011

; ---- the seven sprites in the bottom border
ground_sprite_x         !byte 24, 72, 120, 168, 216, <264, <312
GROUND_SPRITE_X_HIGH    = %01100000     ; the last two are beyond 255
ground_pointers_a       !byte 8, 9, 10, 11, 13, 14, 15  ; GROUND_SPRITES_A and _A2

first_spark_delay       !byte 5, 12, 21, 30, 38, 47

; ---- where the flame frames are. Closely packed ones are in groups of four, in
;      which a frame starts two bytes after the one before (see decoder.asm).
!ifdef PRG {
!macro frame_table .part {
        !for .f, 0, FRAME_COUNT - 1 {
        !byte (FRAME_DATA + (.f >> 2) * GROUP_SIZE + (.f & 3) * 2) >> .part & $ff
        }
}
} else {
!ifdef WALL {
!macro frame_table .part {
        !for .f, 0, FRAME_COUNT - 1 {
        !set .group = (.f >> 2) % GROUPS_PER_BANK
        !byte (ROM_FRAMES + .group * GROUP_SIZE + (.f & 3) * 2) >> .part & $ff
        }
}
frame_bank                              ; relative to the first bank of the scene
        !for .f, 0, FRAME_COUNT - 1 { !byte 2 + (.f >> 2) / GROUPS_PER_BANK }
} else {
!macro frame_table .part {
        !for .f, 0, FRAME_COUNT - 1 {
        !byte (ROM_FRAMES + (.f % FRAMES_PER_BANK) * FRAME_SIZE) >> .part & $ff
        }
}
frame_bank
        !for .f, 0, FRAME_COUNT - 1 { !byte 1 + .f / FRAMES_PER_BANK }
}
}
LOW_BYTE                = 0             ; bits to shift
HIGH_BYTE               = 8
frame_low               +frame_table LOW_BYTE
frame_high              +frame_table HIGH_BYTE
