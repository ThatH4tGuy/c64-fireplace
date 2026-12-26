; ============================================================================
;  Locks CIA timer A to the raster beam
; ============================================================================
;  Afterwards the timer counts once through every raster line, always with the
;  same value at the same position. The raster interrupt reads it to find out
;  how late it is.
;
;  To find the start of a line, the raster register is read once every
;  CYCLES_PER_LINE - 1 cycles. So each read is one cycle earlier within its
;  line. The first one that still sees the old line number marks the edge.
; ============================================================================
!if SYNC_ON_NEW_PAGE { !align 255, 0 }

!zone lock_timer
lock_timer
!ifdef PRG {
        lda #0                  ; the KERNAL left it running
        sta TIMER_A_CONTROL
}
        lda #CYCLES_PER_LINE - 1
        sta TIMER_A
        lda #0
        sta TIMER_A_HIGH

.wait_for_line_256
        lda VIC_CONTROL
        bpl .wait_for_line_256
.wait_for_line_0
        lda VIC_CONTROL
        bmi .wait_for_line_0
        ldy #$10                ; from here on there are enough lines without badlines
.wait_for_line_16
        cpy VIC_RASTER
        bne .wait_for_line_16
!ifdef NTSC {
        nop                     ; never let the first step end the search
}

.next_line                      ; cycles:
        iny                     ; 2
        ldx #9                  ; 2
.delay  dex                     ; 9 * 5 - 1
        bne .delay
        nop                     ; 2
        nop                     ; 2
!ifdef NTSC {
        nop                     ; 2
}
        bit temp                ; 3
        cpy VIC_RASTER          ; 4
        beq .next_line          ; 3    together 62, NTSC 64
        !if >* != >.next_line { !error "the sync loop crosses a page" }

        ldx #TIMER_PHASE        ; fine adjustment in steps of one cycle
        stx .jump + 1
.jump   bpl * + 2               ; into the clock slide
        !if >* != >(* + TIMER_PHASE) { !error "the sync slide crosses a page" }
        +clock_slide
        lda #START_TIMER
        sta TIMER_A_CONTROL
        rts
