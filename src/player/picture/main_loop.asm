; ============================================================================
;  Main loop: prepares one flame frame after the other
; ============================================================================
!zone main_loop
main_loop
        ldx frame
        lda frame_level,x       ; the surroundings follow the flames
        sta fire_level
!if SPRITE_SPARKS = 0 {
        jsr remove_sparks
}
        jsr decode_frame
        jsr move_sparks
        lda hidden_buffer
        bne .buffer_b
        jsr recolour_screen_a
        jmp .next_frame
.buffer_b
        jsr recolour_screen_b

.next_frame
        inc frame
        lda frame
        cmp #FRAME_COUNT
        bne .done
        lda #0
        sta frame
.done   lda #1
        sta frame_is_ready

.wait
!ifndef PRG {
        lda wanted_scene
        cmp scene
        beq .same_scene
        jmp SWITCHER
.same_scene
}
        lda frame_is_ready      ; the interrupt swaps the buffers and clears this
        bne .wait
        jmp main_loop

; ----------------------------------------------------------------------------
; Copy Y pages from page A to page X. See the macro 'copy'.
!zone copy_pages
copy_pages
        sta .load + 2
        stx .store + 2
        ldx #0
.load   lda $ff00,x
.store  sta $ff00,x
        inx
        bne .load
        inc .load + 2
        inc .store + 2
        dey
        bne .load
        rts
