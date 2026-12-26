; ============================================================================
;  Changes the scene (cartridge only)
; ============================================================================
!ifdef PRG {
        !byte 1, 7, 13          ; not used, but keeps the PRGs identical to the release
} else {
; First ROM bank of every scene, in the order of the F keys:
; study, christmas, inside, dark, camp fire
scene_banks
        !byte 1, 13, 19, 26, 7

; ----------------------------------------------------------------------------
; Fetches the player that belongs to the wanted scene and starts it. It would
; overwrite itself, so it is copied to SWITCHER at the start of the program.
switcher
!pseudopc SWITCHER {
!zone switcher
        sei
        lda #PICTURE_OFF
        sta VIC_CONTROL
        lda #0
        sta SPRITE_ENABLE
        sta BORDER_COLOUR
        ldx wanted_scene
        lda player_banks,x
        sta ROM_BANK

        ldy #>$0c00             ; pages to copy
        lda #>ROM_PLAYER
        sta .load + 2
        lda #>PLAYER
        sta .store + 2
        ldx #0
.load   lda ROM_PLAYER,x
.store  sta PLAYER,x
        inx
        bne .load
        inc .load + 2
        inc .store + 2
        dey
        bne .load
        jmp PLAYER_RESTART

; ROM bank with the player of every scene, in the same order as scene_banks
player_banks
        !byte 0, 0, 20, 27, 0
}
        !if * - switcher > $80 { !error "the switcher is too long" }
}
