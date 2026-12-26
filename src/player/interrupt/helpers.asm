; ============================================================================
;  Showing the buffers, and random numbers
; ============================================================================

; Show the finished buffer; the other one becomes the hidden one
!zone show_buffer
show_buffer_a
        ldx #0
        beq .show_buffer_x
swap_buffers
        ldx hidden_buffer
        txa
        eor #1
        sta hidden_buffer
.show_buffer_x
        lda buffer_vic_memory,x
        sta VIC_MEMORY
        lda buffer_vic_bank,x
        sta VIC_BANK
        rts

; ----------------------------------------------------------------------------
; Returns a random number in A, another one in random_state + 1, and a clear
; carry. Keeps X. It is a 16 bit Galois shift register, moved on by 3 steps.
!zone random
random  lda random_state
        ldy #3
.step   lsr random_state + 1
        ror
        bcc .no_feedback
        pha
        lda random_state + 1
        eor #$b4
        sta random_state + 1
        pla
.no_feedback
        dey
        bne .step
        sta random_state
        ora random_state + 1    ; The interrupt may have changed it in between.
        bne .not_zero           ; It would never recover from 0.
        inc random_state
.not_zero
        lda random_state
        clc
        rts
