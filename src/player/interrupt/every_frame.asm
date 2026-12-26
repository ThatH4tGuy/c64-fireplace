; ============================================================================
;  Once per video frame: buffers, lights, keyboard and sound
; ============================================================================
;  Part of the raster interrupt. It runs after the last split of a frame.
; ============================================================================
; Keys, as bits of KEYBOARD_ROWS when the first column is selected
FIRST_KEYBOARD_COLUMN   = %11111110
KEY_F7                  = %00001000
KEY_F1                  = %00010000
KEY_F3                  = %00100000
KEY_F5                  = %01000000

; Chance per video frame, out of 256
SNAP_CHANCE             = 20
POP_CHANCE              = 6

!zone every_frame
every_frame
        ldx split_count
        stx split_index
        +prepare_split

; ------------------------------------------------------------ swap the buffers
        inc video_frames
        lda frame_is_ready
        beq .no_swap
        lda video_frames
        cmp #VIDEO_FRAMES_PER_FRAME
        bcc .no_swap
        lda #0
        sta video_frames
        sta frame_is_ready
        jsr swap_buffers
.no_swap

!if SPRITE_SPARKS {
        jsr show_spark_sprites
}
!ifdef NTSC {
        cli                     ; the next split may come before the rest is done
}

; ------------------------------------------------------------ blinking lights
        dec phase_countdown
        bne .candles
        lda #VIDEO_FRAMES_PER_PHASE
        sta phase_countdown
        ldx light_phase
        inx
        txa
        and #7
        sta light_phase

; ------------------------------------- candles, each flickers in its own rhythm
.candles
        ldx #CANDLE_COUNT - 1
.candle dec candle_countdown,x
        bne .next_candle
        jsr random
        and #7
        sta candle_level,x
        lda random_state + 1
        and #7
        adc #3                  ; stays like this for 3-10 video frames
        sta candle_countdown,x
.next_candle
        dex
        bpl .candle

; ---------------------------------------- the cat sleeps, but sometimes has a look
        dec eyes_countdown
        bne .keyboard
        jsr random
        ldx eyes_open
        bne .shut_eyes
        and #1
        bne .keep_sleeping
        inc eyes_open
        lda random_state + 1    ; for 1.3-2.5 seconds
        and #%00111111
        ora #%01000000
        bne .set_eyes_countdown
.shut_eyes
        dec eyes_open
.keep_sleeping
        lda random_state + 1    ; next chance to wake up in 2.5-5 seconds
        ora #%10000000
.set_eyes_countdown
        sta eyes_countdown

; ------------------------------------------------------------------- keyboard
.keyboard
        lda #FIRST_KEYBOARD_COLUMN
        sta KEYBOARD_COLUMNS
        lda KEYBOARD_ROWS
        cmp KEYBOARD_ROWS       ; bouncing: look again in the next frame
        bne .sound
        eor #$ff
!ifdef PRG {
        and #KEY_F7 | KEY_F1 | KEY_F3 | KEY_F5
} else {
        and #KEY_F7 | KEY_F1 | KEY_F3
}
        tax
        eor keys_held
        stx keys_held
        and keys_held           ; only those that have just been pressed
        beq .sound
!ifdef PRG {
        and #KEY_F7
        beq .sound
} else {
        asl
        asl                     ; moves F3 to the sign bit
        bpl .not_f3
        ldx wanted_scene        ; F3: the next one
        inx
        cpx #SCENE_COUNT
        bcc .set_scene
        ldx #0
        beq .set_scene
.not_f3 asl
        bpl .not_f1
        ldx wanted_scene        ; F1: the previous one
        dex
        bpl .set_scene
        ldx #SCENE_COUNT - 1
.set_scene
        stx wanted_scene
        jmp .sound
.not_f1
}
        lda volume              ; F7
        eor #SOUND_ON
        sta volume

; ---------------------------------------------------------------- fire sounds
.sound  lda volume
        sta FILTER_MODE_VOLUME

        jsr random
        cmp #SNAP_CHANCE
        bcs .no_snap
        lda random_state + 1    ; a sharp snap
        ora #%01100000
        sta VOICE_1_PITCH
        lda #$02
        sta VOICE_1_ATTACK_DECAY
        lda #NOISE_OFF
        sta VOICE_1_CONTROL
        lda #NOISE_ON
        sta VOICE_1_CONTROL
.no_snap
        jsr random
        cmp #POP_CHANCE
        bcs .no_pop
        and #3                  ; the deeper pop of a log
        adc #$0c
        sta VOICE_2_PITCH
        lda #$04
        sta VOICE_2_ATTACK_DECAY
        lda #NOISE_OFF
        sta VOICE_2_CONTROL
        lda #NOISE_ON
        sta VOICE_2_CONTROL
.no_pop jsr random              ; the roar is never quite the same
        and #7
        adc #$10
        sta FILTER_CUTOFF
        jmp end_interrupt
