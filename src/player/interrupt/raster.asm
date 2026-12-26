; ============================================================================
;  Raster interrupt: changes the border colour
; ============================================================================
;  It is raised on the line before a colour change, but the delay until it
;  starts varies by a few cycles. The timer tells how many. A jump into a clock
;  slide evens this out, so that the colour always changes in the same cycle, before the
;  line becomes visible.
;
;  All of this has to stay in one page, because a branch across pages takes
;  longer.
; ============================================================================
!if SPRITE_SPARKS {
GROUND_SPLIT = 2                ; number of the split at line 200, between fire and ash
}

        !align 255, 0
!zone raster_interrupt
raster_interrupt
!ifdef PRG {
        pha                     ; on the cartridge the KERNAL does this,
        txa
        pha
        tya
        pha
        ldx #3                  ; and takes 29 cycles for it
.delay  dex
        bne .delay
}
        lda TIMER_A
        eor #$3f                ; counts down, but we have to skip more if we are late
        sta .jump + 1
next_border_colour
        ldx #0                  ; changed below
.jump   bpl * + 2               ; into the clock slide
        +clock_slide
        stx BORDER_COLOUR

        ldx split_index
        dex
        beq every_frame         ; that was the last one, below the picture
        stx split_index
        +prepare_split
!if SPRITE_SPARKS {
        cpx #GROUND_SPLIT
        bne end_interrupt
        jsr show_ground_sprites
}

end_interrupt
        pla
        tay
        pla
        tax
        pla
ignore_interrupt
        rti
