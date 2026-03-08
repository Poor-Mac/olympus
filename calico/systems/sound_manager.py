"""Sound manager — programmatic audio synthesis and playback."""

import numpy as np
import pygame


# Audio settings
SAMPLE_RATE = 22050
DTYPE = np.int16
MAX_AMP = 32767


class SoundManager:
    """Generates and plays all game audio using synthesized waveforms."""

    def __init__(self):
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
        pygame.mixer.set_num_channels(16)  # Allow many simultaneous sounds

        self.sounds = {}        # name → pygame.mixer.Sound
        self.music_tracks = {}  # name → pygame.mixer.Sound
        self.sfx_volume = 0.7
        self.music_volume = 0.5
        self.current_music = None
        self.current_music_name = None

        self._generate_all_sfx()
        self._generate_all_music()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def play(self, name):
        """Play a one-shot SFX."""
        if name in self.sounds:
            snd = self.sounds[name]
            snd.set_volume(self.sfx_volume)
            snd.play()

    def play_music(self, name):
        """Start looping a music track (stops previous)."""
        if self.current_music_name == name:
            return  # Already playing
        self.stop_music()
        if name in self.music_tracks:
            self.current_music = self.music_tracks[name]
            self.current_music.set_volume(self.music_volume)
            self.current_music.play(loops=-1)
            self.current_music_name = name

    def stop_music(self):
        """Stop the current music track."""
        if self.current_music is not None:
            self.current_music.stop()
            self.current_music = None
            self.current_music_name = None

    def set_sfx_volume(self, vol):
        """Set SFX volume (0.0 - 1.0)."""
        self.sfx_volume = max(0.0, min(1.0, vol))

    def set_music_volume(self, vol):
        """Set music volume (0.0 - 1.0)."""
        self.music_volume = max(0.0, min(1.0, vol))
        if self.current_music is not None:
            self.current_music.set_volume(self.music_volume)

    # ------------------------------------------------------------------
    # Waveform primitives
    # ------------------------------------------------------------------

    def _sine(self, freq, duration, volume=1.0):
        """Generate a sine wave."""
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        wave = np.sin(2 * np.pi * freq * t) * volume
        return wave

    def _square(self, freq, duration, volume=1.0):
        """Generate a square wave (softer, 50% duty)."""
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        wave = np.sign(np.sin(2 * np.pi * freq * t)) * volume * 0.5
        return wave

    def _noise(self, duration, volume=1.0):
        """Generate white noise."""
        n = int(SAMPLE_RATE * duration)
        wave = np.random.uniform(-1, 1, n) * volume
        return wave

    def _sweep(self, freq_start, freq_end, duration, volume=1.0):
        """Generate a frequency sweep (linear)."""
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        freq = np.linspace(freq_start, freq_end, n)
        phase = np.cumsum(freq) / SAMPLE_RATE
        wave = np.sin(2 * np.pi * phase) * volume
        return wave

    def _envelope(self, wave, attack=0.01, decay=0.05, sustain_level=0.7, release=0.1):
        """Apply an ADSR-like envelope to a waveform."""
        n = len(wave)
        env = np.ones(n)

        attack_n = int(SAMPLE_RATE * attack)
        decay_n = int(SAMPLE_RATE * decay)
        release_n = int(SAMPLE_RATE * release)

        # Attack
        if attack_n > 0:
            env[:attack_n] = np.linspace(0, 1, attack_n)

        # Decay
        decay_start = attack_n
        decay_end = min(decay_start + decay_n, n)
        if decay_end > decay_start:
            env[decay_start:decay_end] = np.linspace(1, sustain_level,
                                                      decay_end - decay_start)

        # Sustain is already at sustain_level from decay end

        # Release
        if release_n > 0 and n > release_n:
            env[-release_n:] = np.linspace(sustain_level, 0, release_n)

        return wave * env

    def _fade_out(self, wave, duration=0.05):
        """Apply a quick fade-out to avoid clicks."""
        n = int(SAMPLE_RATE * duration)
        if n > 0 and len(wave) > n:
            wave[-n:] *= np.linspace(1, 0, n)
        return wave

    def _fade_in(self, wave, duration=0.01):
        """Apply a quick fade-in to avoid clicks."""
        n = int(SAMPLE_RATE * duration)
        if n > 0 and len(wave) > n:
            wave[:n] *= np.linspace(0, 1, n)
        return wave

    def _mix(self, *waves):
        """Mix multiple waveforms together (all same length)."""
        max_len = max(len(w) for w in waves)
        result = np.zeros(max_len)
        for w in waves:
            result[:len(w)] += w
        # Normalize to prevent clipping
        peak = np.max(np.abs(result))
        if peak > 1.0:
            result /= peak
        return result

    def _to_sound(self, wave):
        """Convert a float waveform (-1 to 1) to a pygame Sound."""
        # Clip and convert
        wave = np.clip(wave, -1.0, 1.0)
        samples = (wave * MAX_AMP).astype(DTYPE)
        # Match mixer channel count (usually 2 for stereo)
        num_channels = pygame.mixer.get_init()[2]
        if num_channels == 2:
            # Duplicate mono to stereo
            samples = np.column_stack([samples, samples])
        else:
            samples = samples.reshape(-1, 1)
        return pygame.sndarray.make_sound(samples)

    # ------------------------------------------------------------------
    # SFX Generation
    # ------------------------------------------------------------------

    def _generate_all_sfx(self):
        """Generate all sound effects."""
        self.sounds["ball_kick"] = self._gen_ball_kick()
        self.sounds["ball_shoot"] = self._gen_ball_shoot()
        self.sounds["ball_pickup"] = self._gen_ball_pickup()
        self.sounds["ball_bounce"] = self._gen_ball_bounce()
        self.sounds["ball_loose"] = self._gen_ball_loose()
        self.sounds["goal_scored"] = self._gen_goal_scored()
        self.sounds["missed_shot"] = self._gen_missed_shot()
        self.sounds["countdown_tick"] = self._gen_countdown_tick()
        self.sounds["countdown_fight"] = self._gen_countdown_fight()
        self.sounds["whistle"] = self._gen_whistle()

    def _gen_ball_kick(self):
        """Short mid-freq pop — pass sound."""
        pop = self._sine(350, 0.06, 0.5)
        pop = self._envelope(pop, attack=0.002, decay=0.02, sustain_level=0.1, release=0.02)
        click = self._noise(0.02, 0.3)
        click = self._envelope(click, attack=0.001, decay=0.01, sustain_level=0.0, release=0.005)
        wave = self._mix(pop, click)
        return self._to_sound(self._fade_out(wave))

    def _gen_ball_shoot(self):
        """Louder, punchier pop with bass — shot sound."""
        pop = self._sine(280, 0.1, 0.7)
        pop = self._envelope(pop, attack=0.002, decay=0.03, sustain_level=0.2, release=0.04)
        bass = self._sine(100, 0.12, 0.5)
        bass = self._envelope(bass, attack=0.002, decay=0.04, sustain_level=0.0, release=0.06)
        click = self._noise(0.03, 0.4)
        click = self._envelope(click, attack=0.001, decay=0.015, sustain_level=0.0, release=0.01)
        wave = self._mix(pop, bass, click)
        return self._to_sound(self._fade_out(wave))

    def _gen_ball_pickup(self):
        """Quick ascending blip."""
        wave = self._sweep(400, 900, 0.06, 0.35)
        wave = self._envelope(wave, attack=0.003, decay=0.02, sustain_level=0.1, release=0.02)
        return self._to_sound(self._fade_out(wave))

    def _gen_ball_bounce(self):
        """Short hollow knock."""
        tone = self._sine(500, 0.04, 0.4)
        tone = self._envelope(tone, attack=0.001, decay=0.015, sustain_level=0.0, release=0.02)
        click = self._noise(0.015, 0.25)
        click = self._envelope(click, attack=0.001, decay=0.005, sustain_level=0.0, release=0.005)
        wave = self._mix(tone, click)
        return self._to_sound(self._fade_out(wave))

    def _gen_ball_loose(self):
        """Descending warble — ball knocked free."""
        wave = self._sweep(600, 200, 0.15, 0.4)
        wave = self._envelope(wave, attack=0.005, decay=0.05, sustain_level=0.2, release=0.06)
        return self._to_sound(self._fade_out(wave))

    def _gen_goal_scored(self):
        """Triumphant ascending fanfare — major chord burst."""
        dur = 0.8
        # C major chord ascending: C4, E4, G4, C5
        c4 = self._sine(262, dur, 0.4)
        e4 = self._sine(330, dur, 0.35)
        g4 = self._sine(392, dur, 0.35)
        c5 = self._sine(523, dur, 0.3)
        chord = self._mix(c4, e4, g4, c5)
        chord = self._envelope(chord, attack=0.02, decay=0.1, sustain_level=0.6, release=0.3)

        # Add an ascending sweep underneath
        sweep = self._sweep(200, 800, 0.3, 0.2)
        sweep = self._envelope(sweep, attack=0.01, decay=0.1, sustain_level=0.0, release=0.1)

        wave = self._mix(chord, sweep)
        return self._to_sound(self._fade_out(wave, 0.1))

    def _gen_missed_shot(self):
        """Descending tone — disappointment."""
        wave = self._sweep(500, 180, 0.4, 0.35)
        wave = self._envelope(wave, attack=0.01, decay=0.1, sustain_level=0.3, release=0.15)
        return self._to_sound(self._fade_out(wave))

    def _gen_countdown_tick(self):
        """Short high-pitched click/beep."""
        wave = self._sine(880, 0.08, 0.5)
        wave = self._envelope(wave, attack=0.002, decay=0.02, sustain_level=0.2, release=0.03)
        return self._to_sound(self._fade_out(wave))

    def _gen_countdown_fight(self):
        """Rising chord burst — FIGHT!"""
        dur = 0.3
        c5 = self._sine(523, dur, 0.4)
        e5 = self._sine(659, dur, 0.35)
        g5 = self._sine(784, dur, 0.3)
        chord = self._mix(c5, e5, g5)
        chord = self._envelope(chord, attack=0.01, decay=0.05, sustain_level=0.5, release=0.15)
        sweep = self._sweep(300, 900, 0.15, 0.2)
        sweep = self._envelope(sweep, attack=0.005, decay=0.05, sustain_level=0.0, release=0.05)
        wave = self._mix(chord, sweep)
        return self._to_sound(self._fade_out(wave))

    def _gen_whistle(self):
        """High sine tone with slight vibrato — match end."""
        dur = 0.6
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        # Vibrato: slight frequency modulation
        freq = 1200 + 30 * np.sin(2 * np.pi * 8 * t)
        phase = np.cumsum(freq) / SAMPLE_RATE
        wave = np.sin(2 * np.pi * phase) * 0.4
        wave = self._envelope(wave, attack=0.02, decay=0.05, sustain_level=0.7, release=0.2)
        return self._to_sound(self._fade_out(wave))

    # ------------------------------------------------------------------
    # Music Generation
    # ------------------------------------------------------------------

    def _generate_all_music(self):
        """Generate all music loops."""
        self.music_tracks["music_menu"] = self._gen_music_menu()
        self.music_tracks["music_match"] = self._gen_music_match()
        self.music_tracks["music_goal"] = self._gen_music_goal()

    def _gen_music_menu(self):
        """Slow arpeggiated chords — Renaissance-ish ambient.

        Progression: C-Am-F-G, each chord arpeggiated over ~2 seconds.
        Total loop: ~8 seconds.
        """
        # Note frequencies
        notes = {
            "C3": 131, "D3": 147, "E3": 165, "F3": 175, "G3": 196, "A3": 220,
            "C4": 262, "D4": 294, "E4": 330, "F4": 349, "G4": 392, "A4": 440,
            "C5": 523, "E5": 659, "G5": 784,
        }

        note_dur = 0.5  # Each arpeggio note
        vol = 0.12

        # Chords as arpeggio sequences (low to high)
        chords = [
            [notes["C3"], notes["E3"], notes["G3"], notes["C4"]],   # C major
            [notes["A3"], notes["C4"], notes["E4"], notes["A4"]],   # A minor
            [notes["F3"], notes["A3"], notes["C4"], notes["F4"]],   # F major
            [notes["G3"], notes["D4"], notes["G4"], notes["D4"]],   # G (drone-like)
        ]

        sections = []
        for chord in chords:
            for note_freq in chord:
                tone = self._sine(note_freq, note_dur, vol)
                # Add a slight harmonic for warmth
                harmonic = self._sine(note_freq * 2, note_dur, vol * 0.3)
                note_wave = self._mix(tone, harmonic)
                note_wave = self._envelope(note_wave, attack=0.03, decay=0.1,
                                           sustain_level=0.6, release=0.15)
                sections.append(note_wave)

        wave = np.concatenate(sections)
        wave = self._fade_in(wave, 0.05)
        wave = self._fade_out(wave, 0.05)
        return self._to_sound(wave)

    def _gen_music_match(self):
        """Rhythmic low drone with subtle energy — match ambient.

        ~4 second loop with pulsing bass and filtered noise.
        """
        dur = 4.0
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)

        # Pulsing bass drone (D2 ~73Hz)
        pulse_freq = 2.0  # 2 Hz pulse
        bass = np.sin(2 * np.pi * 73 * t) * 0.15
        pulse = 0.5 + 0.5 * np.sin(2 * np.pi * pulse_freq * t)
        bass *= pulse

        # Subtle crowd-like noise (very quiet, filtered)
        crowd = self._noise(dur, 0.04)
        # Simple low-pass: running average
        kernel_size = 50
        kernel = np.ones(kernel_size) / kernel_size
        crowd = np.convolve(crowd, kernel, mode='same')

        # Rhythmic mid tone (subtle)
        beat_period = 0.5  # 120 BPM feel
        mid = np.zeros(n)
        beat_n = int(SAMPLE_RATE * 0.08)
        for i in range(int(dur / beat_period)):
            start = int(i * beat_period * SAMPLE_RATE)
            end = min(start + beat_n, n)
            if end > start:
                beat_t = np.linspace(0, 0.08, end - start, endpoint=False)
                beat = np.sin(2 * np.pi * 146 * beat_t) * 0.06  # D3
                beat *= np.exp(-beat_t * 30)  # Quick decay
                mid[start:end] += beat

        wave = self._mix(bass, crowd, mid)
        wave = self._fade_in(wave, 0.05)
        wave = self._fade_out(wave, 0.05)
        return self._to_sound(wave)

    def _gen_music_goal(self):
        """Bright major chord celebration — ~3 second loop."""
        dur = 3.0
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)

        # Bright C major chord with octaves
        c4 = np.sin(2 * np.pi * 262 * t) * 0.12
        e4 = np.sin(2 * np.pi * 330 * t) * 0.10
        g4 = np.sin(2 * np.pi * 392 * t) * 0.10
        c5 = np.sin(2 * np.pi * 523 * t) * 0.08

        chord = self._mix(c4, e4, g4, c5)

        # Pulsing rhythm (festive feel)
        pulse = 0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)  # 3 Hz pulse
        chord *= pulse

        # Add ascending arpeggios on top
        arp_notes = [523, 659, 784, 1047]  # C5, E5, G5, C6
        arp_dur = 0.15
        arp = np.zeros(n)
        for i, freq in enumerate(arp_notes):
            start = int(i * arp_dur * SAMPLE_RATE)
            arp_n = int(arp_dur * SAMPLE_RATE)
            end = min(start + arp_n, n)
            if end > start:
                arp_t = np.linspace(0, arp_dur, end - start, endpoint=False)
                tone = np.sin(2 * np.pi * freq * arp_t) * 0.08
                tone *= np.exp(-arp_t * 10)
                arp[start:end] += tone

        wave = self._mix(chord, arp)
        wave = self._envelope(wave, attack=0.05, decay=0.2, sustain_level=0.7, release=0.3)
        wave = self._fade_in(wave, 0.05)
        wave = self._fade_out(wave, 0.05)
        return self._to_sound(wave)
