; ============================================================================
;  Macros
; ============================================================================

; Set the source pages, target pages and size for copy_pages, and call it
!macro copy .source, .target, .size {
        lda #>.source
        ldx #>.target
        ldy #>.size
        jsr copy_pages
}

; A clock slide of 63 bytes. Jumping to byte n of it takes n cycles less than
; jumping to byte 0. From an even byte the CPU sees CMP #$C9 ... CMP #$C5, NOP,
; from an odd one CMP #$C9 ... CMP $EA, which is one byte and one cycle less.
; Only flags are changed.
!macro clock_slide {
        !fill 61, $c9
        !byte $c5, $ea
}

; Set the raster interrupt for split number X, and end the current one
!macro prepare_split {
        lda split_line,x
        sta VIC_RASTER
        lda split_control,x
        sta VIC_CONTROL
        lda split_colour,x
        sta next_border_colour + 1
        asl VIC_IRQ_STATUS
}
