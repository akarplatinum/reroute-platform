/**
 * Title Manipulation Detection & Monitoring System
 */

export interface TitleAnalysis {
  listing_id: string;
  canonical_title: string;
  marketplace_title: string;
  
  // Quality metrics
  title_quality_score: number;
  manipulation_score: number;
  
  // Specific indicators
  keyword_stuffing_detected: boolean;
  keyword_density: number;
  repeated_words_count: number;
  all_caps_words_count: number;
  
  // Deviation from canonical
  levenshtein_distance: number;
  added_keywords: string[];
  removed_keywords: string[];
  
  // Flags
  manipulation_indicators: string[];
}

export interface TitleChange {
  listing_id: string;
  product_id: string;
  old_title: string;
  new_title: string;
  change_type: string;
  keywords_added: string[];
  keywords_removed: string[];
  manipulation_score: number;
  changed_at: Date;
}

export class TitleMonitor {
  constructor(private db: any) {}
  
  /**
   * Analyze title for manipulation indicators
   */
  analyzeTitleManipulation(canonicalTitle: string, marketplaceTitle: string, listingId: string): TitleAnalysis {
    const analysis: TitleAnalysis = {
      listing_id: listingId,
      canonical_title: canonicalTitle,
      marketplace_title: marketplaceTitle,
      title_quality_score: 1.0,
      manipulation_score: 0.0,
      keyword_stuffing_detected: false,
      keyword_density: 0,
      repeated_words_count: 0,
      all_caps_words_count: 0,
      levenshtein_distance: 0,
      added_keywords: [],
      removed_keywords: [],
      manipulation_indicators: [],
    };
    
    // Calculate metrics
    analysis.keyword_density = this.calculateKeywordDensity(marketplaceTitle);
    analysis.repeated_words_count = this.countRepeatedWords(marketplaceTitle);
    analysis.all_caps_words_count = this.countAllCapsWords(marketplaceTitle);
    analysis.levenshtein_distance = this.levenshteinDistance(canonicalTitle, marketplaceTitle);
    
    const { added, removed } = this.extractKeywordChanges(canonicalTitle, marketplaceTitle);
    analysis.added_keywords = added;
    analysis.removed_keywords = removed;
    
    // Score manipulation
    let manipScore = 0;
    
    // High keyword density (> 30% keywords)
    if (analysis.keyword_density > 0.3) {
      manipScore += 0.3;
      analysis.manipulation_indicators.push('high_keyword_density');
    }
    
    // Many repeated words (> 3)
    if (analysis.repeated_words_count > 3) {
      manipScore += 0.2;
      analysis.manipulation_indicators.push('repeated_words');
    }
    
    // Excessive all-caps (> 5 words)
    if (analysis.all_caps_words_count > 5) {
      manipScore += 0.2;
      analysis.manipulation_indicators.push('excessive_caps');
    }
    
    // Large deviation from canonical (> 50 chars different)
    if (analysis.levenshtein_distance > 50) {
      manipScore += 0.3;
      analysis.manipulation_indicators.push('large_deviation');
    }
    
    // Many added keywords (> 10)
    if (analysis.added_keywords.length > 10) {
      manipScore += 0.2;
      analysis.manipulation_indicators.push('keyword_stuffing');
      analysis.keyword_stuffing_detected = true;
    }
    
    // Title too long (> 200 chars)
    if (marketplaceTitle.length > 200) {
      manipScore += 0.15;
      analysis.manipulation_indicators.push('excessive_length');
    }
    
    // Contains marketing spam words
    const spamWords = ['best', 'top', 'sale', 'deal', 'hot', 'new', 'free shipping', 'prime'];
    const lowerTitle = marketplaceTitle.toLowerCase();
    const spamCount = spamWords.filter(word => lowerTitle.includes(word)).length;
    if (spamCount > 3) {
      manipScore += 0.15;
      analysis.manipulation_indicators.push('marketing_spam');
    }
    
    analysis.manipulation_score = Math.min(manipScore, 1.0);
    analysis.title_quality_score = Math.max(1.0 - analysis.manipulation_score, 0.0);
    
    return analysis;
  }
  
  /**
   * Monitor title changes over time
   */
  async detectTitleChange(listingId: string, newTitle: string): Promise<TitleChange | null> {
    // Get current title from database
    const listing = await this.db.get(
      'SELECT product_id, marketplace_title FROM marketplace_listings WHERE listing_id = ?',
      listingId
    );
    
    if (!listing) {
      return null;
    }
    
    const oldTitle = listing.marketplace_title;
    
    // No change
    if (oldTitle === newTitle) {
      return null;
    }
    
    // Analyze the change
    const { added, removed } = this.extractKeywordChanges(oldTitle, newTitle);
    const changeType = this.classifyChange(oldTitle, newTitle, added, removed);
    const manipScore = this.scoreChangeManipulation(added, removed, changeType);
    
    const change: TitleChange = {
      listing_id: listingId,
      product_id: listing.product_id,
      old_title: oldTitle,
      new_title: newTitle,
      change_type: changeType,
      keywords_added: added,
      keywords_removed: removed,
      manipulation_score: manipScore,
      changed_at: new Date(),
    };
    
    // Record in title_history
    await this.recordTitleChange(change);
    
    return change;
  }
  
  /**
   * Record title change in history
   */
  private async recordTitleChange(change: TitleChange): Promise<void> {
    const manipIndicators = this.getManipulationIndicators(change);
    
    await this.db.run(
      `INSERT INTO title_history (
        listing_id, product_id, old_title, new_title,
        change_type, keywords_added, keywords_removed,
        chars_added, chars_removed, levenshtein_distance,
        manipulation_score, manipulation_indicators, changed_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      change.listing_id,
      change.product_id,
      change.old_title,
      change.new_title,
      change.change_type,
      JSON.stringify(change.keywords_added),
      JSON.stringify(change.keywords_removed),
      change.new_title.length - change.old_title.length,
      change.old_title.length - change.new_title.length,
      this.levenshteinDistance(change.old_title, change.new_title),
      change.manipulation_score,
      JSON.stringify(manipIndicators),
      change.changed_at.toISOString()
    );
  }
  
  /**
   * Calculate keyword density
   */
  private calculateKeywordDensity(title: string): number {
    const words = title.toLowerCase().split(/\s+/);
    
    // Common keywords that indicate stuffing
    const keywords = ['for', 'with', 'pack', 'set', 'best', 'new', 'free', 'sale'];
    const keywordCount = words.filter(w => keywords.includes(w)).length;
    
    return words.length > 0 ? keywordCount / words.length : 0;
  }
  
  /**
   * Count repeated words
   */
  private countRepeatedWords(title: string): number {
    const words = title.toLowerCase().split(/\s+/);
    const wordCounts: Record<string, number> = {};
    
    for (const word of words) {
      if (word.length > 3) { // Only count substantial words
        wordCounts[word] = (wordCounts[word] || 0) + 1;
      }
    }
    
    // Count words that appear more than once
    return Object.values(wordCounts).filter(count => count > 1).length;
  }
  
  /**
   * Count all-caps words
   */
  private countAllCapsWords(title: string): number {
    const words = title.split(/\s+/);
    return words.filter(w => w.length > 2 && w === w.toUpperCase() && /[A-Z]/.test(w)).length;
  }
  
  /**
   * Calculate Levenshtein distance
   */
  private levenshteinDistance(str1: string, str2: string): number {
    const m = str1.length;
    const n = str2.length;
    const dp: number[][] = Array(m + 1).fill(null).map(() => Array(n + 1).fill(0));
    
    for (let i = 0; i <= m; i++) dp[i][0] = i;
    for (let j = 0; j <= n; j++) dp[0][j] = j;
    
    for (let i = 1; i <= m; i++) {
      for (let j = 1; j <= n; j++) {
        if (str1[i - 1] === str2[j - 1]) {
          dp[i][j] = dp[i - 1][j - 1];
        } else {
          dp[i][j] = Math.min(
            dp[i - 1][j] + 1,    // deletion
            dp[i][j - 1] + 1,    // insertion
            dp[i - 1][j - 1] + 1 // substitution
          );
        }
      }
    }
    
    return dp[m][n];
  }
  
  /**
   * Extract keyword changes
   */
  private extractKeywordChanges(oldTitle: string, newTitle: string): { added: string[], removed: string[] } {
    const oldWords = new Set(this.normalizeTitle(oldTitle).split(/\s+/));
    const newWords = new Set(this.normalizeTitle(newTitle).split(/\s+/));
    
    const added = [...newWords].filter(w => !oldWords.has(w) && w.length > 2);
    const removed = [...oldWords].filter(w => !newWords.has(w) && w.length > 2);
    
    return { added, removed };
  }
  
  /**
   * Classify change type
   */
  private classifyChange(oldTitle: string, newTitle: string, added: string[], removed: string[]): string {
    const oldLen = oldTitle.length;
    const newLen = newTitle.length;
    
    // Major rewrite
    if (Math.abs(oldLen - newLen) > oldLen * 0.5) {
      return 'major_rewrite';
    }
    
    // Keyword stuffing
    if (added.length > 5 && removed.length < 2) {
      return 'keyword_added';
    }
    
    // Keyword removal
    if (removed.length > 5 && added.length < 2) {
      return 'keyword_removed';
    }
    
    // Reordering
    if (added.length === 0 && removed.length === 0 && oldTitle !== newTitle) {
      return 'reordered';
    }
    
    return 'minor_edit';
  }
  
  /**
   * Score change for manipulation
   */
  private scoreChangeManipulation(added: string[], removed: string[], changeType: string): number {
    let score = 0;
    
    if (changeType === 'keyword_added') {
      score += 0.4;
    }
    
    if (added.length > 10) {
      score += 0.3;
    }
    
    if (changeType === 'major_rewrite') {
      score += 0.2;
    }
    
    // Check for spam keywords in added words
    const spamWords = ['best', 'top', 'sale', 'deal', 'hot', 'new', 'free'];
    const spamCount = added.filter(w => spamWords.includes(w.toLowerCase())).length;
    if (spamCount > 2) {
      score += 0.2;
    }
    
    return Math.min(score, 1.0);
  }
  
  /**
   * Get manipulation indicators
   */
  private getManipulationIndicators(change: TitleChange): string[] {
    const indicators: string[] = [];
    
    if (change.keywords_added.length > 10) {
      indicators.push('excessive_keywords_added');
    }
    
    if (change.change_type === 'keyword_added') {
      indicators.push('keyword_stuffing');
    }
    
    if (change.change_type === 'major_rewrite') {
      indicators.push('major_rewrite');
    }
    
    return indicators;
  }
  
  /**
   * Normalize title for comparison
   */
  private normalizeTitle(title: string): string {
    return title
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
  
  /**
   * Get high-priority manipulation alerts
   */
  async getManipulationAlerts(limit: number = 50): Promise<any[]> {
    return await this.db.all(
      `SELECT * FROM v_title_manipulation_alerts
       ORDER BY manipulation_score DESC, changed_at DESC
       LIMIT ?`,
      limit
    );
  }
  
  /**
   * Update listing with title analysis
   */
  async updateListingTitleAnalysis(listingId: string, analysis: TitleAnalysis): Promise<void> {
    await this.db.run(
      `UPDATE marketplace_listings SET
        title_quality_score = ?,
        manipulation_score = ?,
        keyword_stuffing_detected = ?,
        keyword_density = ?,
        repeated_words_count = ?,
        all_caps_words_count = ?,
        levenshtein_distance = ?,
        added_keywords = ?,
        removed_keywords = ?,
        updated_at = CURRENT_TIMESTAMP
       WHERE listing_id = ?`,
      analysis.title_quality_score,
      analysis.manipulation_score,
      analysis.keyword_stuffing_detected ? 1 : 0,
      analysis.keyword_density,
      analysis.repeated_words_count,
      analysis.all_caps_words_count,
      analysis.levenshtein_distance,
      JSON.stringify(analysis.added_keywords),
      JSON.stringify(analysis.removed_keywords),
      listingId
    );
  }
  
  /**
   * Get title history for a product
   */
  async getTitleHistory(productId: string, limit: number = 100): Promise<any[]> {
    return await this.db.all(
      `SELECT th.*, ml.marketplace, ml.marketplace_product_id
       FROM title_history th
       JOIN marketplace_listings ml ON th.listing_id = ml.listing_id
       WHERE th.product_id = ?
       ORDER BY th.changed_at DESC
       LIMIT ?`,
      productId,
      limit
    );
  }
  
  /**
   * Mark title change as reviewed
   */
  async markReviewed(titleHistoryId: number, reviewedBy: string, actionTaken: string): Promise<void> {
    await this.db.run(
      `UPDATE title_history SET
        reviewed = 1,
        reviewed_at = CURRENT_TIMESTAMP,
        reviewed_by = ?,
        action_taken = ?
       WHERE id = ?`,
      reviewedBy,
      actionTaken,
      titleHistoryId
    );
  }
}

/**
 * Automated title monitoring service
 */
export class TitleMonitoringService {
  constructor(
    private titleMonitor: TitleMonitor,
    private db: any
  ) {}
  
  /**
   * Run daily title quality audit
   */
  async runDailyAudit(): Promise<{
    listings_checked: number;
    high_manipulation_count: number;
    alerts_created: number;
  }> {
    // Get all active listings
    const listings = await this.db.all(
      `SELECT ml.*, p.canonical_title
       FROM marketplace_listings ml
       JOIN products p ON ml.product_id = p.product_id
       WHERE ml.last_scraped_at > datetime('now', '-7 days')`
    );
    
    let highManipCount = 0;
    let alertsCreated = 0;
    
    for (const listing of listings) {
      const analysis = this.titleMonitor.analyzeTitleManipulation(
        listing.canonical_title,
        listing.marketplace_title,
        listing.listing_id
      );
      
      await this.titleMonitor.updateListingTitleAnalysis(listing.listing_id, analysis);
      
      if (analysis.manipulation_score > 0.7) {
        highManipCount++;
        
        // Create alert (this would send to Slack/email)
        alertsCreated++;
      }
    }
    
    return {
      listings_checked: listings.length,
      high_manipulation_count: highManipCount,
      alerts_created: alertsCreated,
    };
  }
  
  /**
   * Monitor for new title changes in last 24 hours
   */
  async checkRecentChanges(): Promise<TitleChange[]> {
    const listings = await this.db.all(
      `SELECT listing_id, marketplace_title
       FROM marketplace_listings
       WHERE title_changed_at > datetime('now', '-1 day')`
    );
    
    const changes: TitleChange[] = [];
    
    for (const listing of listings) {
      const change = await this.titleMonitor.detectTitleChange(
        listing.listing_id,
        listing.marketplace_title
      );
      
      if (change) {
        changes.push(change);
      }
    }
    
    return changes;
  }
}
